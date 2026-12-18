import os
import logging
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QSplitter, QListWidget, QListWidgetItem, QListView,
    QTextEdit, QProgressBar, QLineEdit
)
from PyQt6.QtCore import Qt, QSize, QThread, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap, QColor
import database
import dicom_utils
import config_manager
from pynetdicom import AE, StoragePresentationContexts

class PacsSenderThread(QThread):
    log_msg = pyqtSignal(str, str) # message, level (info, success, error)
    progress_update = pyqtSignal(int, int) # current, total
    finished_task = pyqtSignal(int, int) # success_count, total
    
    def __init__(self, checked_items_data, pacs_config, patient_context):
        super().__init__()
        self.items = checked_items_data
        self.pacs_ip = pacs_config.get("pacs_ip", "127.0.0.1")
        self.pacs_port = int(pacs_config.get("pacs_port", 4242))
        self.pacs_aet = pacs_config.get("pacs_aet", "ORTHANC").encode('utf-8')
        self.patient_context = patient_context
        
    def run(self):
        total = len(self.items)
        success_count = 0
        
        self.log_msg.emit(f"Starting transmission of {total} files to {self.pacs_ip}:{self.pacs_port}...", "info")
        
        ae = AE(ae_title=b'EKA_RECORD')
        
        from pynetdicom import build_context
        from pydicom.uid import UID
        
        # Build context list, ensuring max length is 127 to leave room for video context
        contexts = []
        for cx in StoragePresentationContexts:
            if cx.abstract_syntax != UID('1.2.840.10008.5.1.4.1.1.77.1.4.1'):
                contexts.append(cx)
            if len(contexts) >= 127:
                break
                
        # Add Video Photographic Image Storage context
        video_context = build_context(UID('1.2.840.10008.5.1.4.1.1.77.1.4.1'), transfer_syntax=[UID('1.2.840.10008.1.2.4.102')])
        contexts.append(video_context)
        
        ae.requested_contexts = contexts
        assoc = ae.associate(self.pacs_ip, self.pacs_port, ae_title=self.pacs_aet)
        
        if not assoc.is_established:
            self.log_msg.emit(f"Failed to connect to PACS at {self.pacs_ip}:{self.pacs_port}", "error")
            self.finished_task.emit(0, total)
            return
            
        for i, item_data in enumerate(self.items):
            filepath = item_data['filepath']
            series_prkey = item_data['series_prkey']
            filename = os.path.basename(filepath)
            
            context = self.patient_context.copy()
            context['series_prkey'] = series_prkey
            
            self.log_msg.emit(f"[{i+1}/{total}] Processing {filename}...", "info")
            
            if self._process_single_file(filepath, context, filename, assoc, i, total):
                success_count += 1
                
            self.progress_update.emit(i + 1, total)
            
        assoc.release()
        self.log_msg.emit(f"Transmission complete. {success_count} out of {total} successful.", "info" if success_count > 0 else "error")
        self.finished_task.emit(success_count, total)

    def _process_single_file(self, filepath, context, filename, assoc, index, total):
        file_ext = os.path.splitext(filepath)[1].lower().strip('.')
        try:
            # Transcode standard image formats
            if file_ext in ['jpg', 'jpeg', 'bmp', 'png']:
                self.log_msg.emit(f"  Transcoding {filename} to DICOM...", "info")
                dcm_filepath = dicom_utils.convert_to_dicom(filepath, context)
            elif file_ext == 'mp4':
                self.log_msg.emit(f"  Transcoding Video {filename} to DICOM...", "info")
                dcm_filepath = dicom_utils.convert_video_to_dicom(filepath, context)
            else:
                # Assume it is a native DICOM file (e.g. .dcm or no extension)
                dcm_filepath = filepath
                
            import pydicom
            try:
                ds = pydicom.dcmread(dcm_filepath)
            except Exception as e:
                self.log_msg.emit(f"  Skipping {filename}: Not a valid DICOM file ({str(e)})", "error")
                return False
            
            self.log_msg.emit(f"  Sending {os.path.basename(dcm_filepath)}...", "info")
            status = assoc.send_c_store(ds)
            
            if status and status.Status == 0x0000:
                self.log_msg.emit(f"  SUCCESS: {filename} sent.", "success")
                return True
            else:
                self.log_msg.emit(f"  FAILED: PACS rejected {filename} (Status: {status.Status if status else 'Unknown'}).", "error")
                return False
                
        except Exception as e:
            self.log_msg.emit(f"  ERROR: Exception while processing {filename}: {str(e)}", "error")
            return False


class ExamListTab(QWidget):
    def __init__(self):
        super().__init__()
        self.current_page = 0
        self.page_size = 100
        
        self.setup_ui()
        self.load_studies()
        self.current_patient_context = None
        self.current_images = []
        self.sender_thread = None
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Search Bar
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by Patient ID, Name, Accession, Description... (Press Enter)")
        self.search_input.returnPressed.connect(self.on_search)
        search_layout.addWidget(self.search_input)
        layout.addLayout(search_layout)
        
        # Header controls
        header_layout = QHBoxLayout()
        self.btn_refresh = QPushButton("Refresh List")
        self.btn_refresh.clicked.connect(self.load_studies)
        
        self.btn_delete = QPushButton("Delete")
        self.btn_delete.setObjectName("btn_delete")
        self.btn_delete.clicked.connect(self.delete_selected_items)
        self.btn_delete.setEnabled(False)
        
        self.btn_pacs = QPushButton("SEND")
        self.btn_pacs.setObjectName("btn_start_exam")
        self.btn_pacs.clicked.connect(self.send_to_pacs)
        self.btn_pacs.setEnabled(False)
        
        header_layout.addWidget(self.btn_refresh)
        header_layout.addStretch()
        header_layout.addWidget(self.btn_delete)
        header_layout.addWidget(self.btn_pacs)
        layout.addLayout(header_layout)
        
        # Top Splitter for Master-Detail view
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # 1. Studies Table (Left)
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        self.studies_table = QTableWidget()
        self.studies_table.setColumnCount(7)
        self.studies_table.setHorizontalHeaderLabels([
            "Study Key", "Date", "Patient Name", "Patient ID", "DOB", "Sex", "Description"
        ])
        self.studies_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.studies_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.studies_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.studies_table.itemSelectionChanged.connect(self.on_study_selected)
        left_layout.addWidget(self.studies_table)
        
        # Pagination and Footer for Studies Table
        footer_layout = QHBoxLayout()
        self.btn_prev = QPushButton("< Prev")
        self.btn_prev.clicked.connect(self.prev_page)
        self.btn_prev.setEnabled(False)
        
        self.lbl_page = QLabel("Page 1")
        
        self.btn_next = QPushButton("Next >")
        self.btn_next.clicked.connect(self.next_page)
        
        self.lbl_footer = QLabel("Note: Maximum 100 rows loaded per page.")
        self.lbl_footer.setStyleSheet("color: gray; font-size: 10px;")
        
        footer_layout.addWidget(self.btn_prev)
        footer_layout.addWidget(self.lbl_page)
        footer_layout.addWidget(self.btn_next)
        footer_layout.addStretch()
        footer_layout.addWidget(self.lbl_footer)
        
        left_layout.addLayout(footer_layout)
        main_splitter.addWidget(left_panel)
        
        # 2. Right Panel (Images List + Logs)
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        right_splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Images List
        self.images_list = QListWidget()
        self.images_list.setViewMode(QListView.ViewMode.IconMode)
        self.images_list.setIconSize(QSize(120, 120))
        self.images_list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.images_list.setSpacing(10)
        right_splitter.addWidget(self.images_list)
        
        # Logs Panel
        log_panel = QWidget()
        log_layout = QVBoxLayout(log_panel)
        log_layout.setContentsMargins(0, 5, 0, 0)
        
        log_label = QLabel("Transmission Log:")
        log_layout.addWidget(log_label)
        
        self.log_console = QTextEdit()
        self.log_console.setReadOnly(True)
        # Inherit background but make it look like a console
        self.log_console.setStyleSheet("QTextEdit { background-color: #121212; color: #CCCCCC; font-family: Consolas, monospace; font-size: 9pt; }")
        log_layout.addWidget(self.log_console)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        log_layout.addWidget(self.progress_bar)
        
        right_splitter.addWidget(log_panel)
        right_splitter.setSizes([400, 200]) # 2/3 images, 1/3 logs
        
        right_layout.addWidget(right_splitter)
        main_splitter.addWidget(right_panel)
        
        # Set sizes (Left 45%, Right 55%)
        main_splitter.setSizes([450, 550])
        
        layout.addWidget(main_splitter)
        
    def on_search(self):
        self.current_page = 0
        self.load_studies()
        
    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self.load_studies()
            
    def next_page(self):
        self.current_page += 1
        self.load_studies()

    def load_studies(self):
        self.studies_table.setRowCount(0)
        search_text = self.search_input.text().strip()
        offset = self.current_page * self.page_size
        
        self.records = database.fetch_studies(search_query=search_text, limit=self.page_size, offset=offset)
        
        for row_idx, record in enumerate(self.records):
            self.studies_table.insertRow(row_idx)
            self.studies_table.setItem(row_idx, 0, QTableWidgetItem(str(record.get('study_prkey', ''))))
            
            dt_str = f"{record.get('study_date', '')} {record.get('study_time', '')}"
            self.studies_table.setItem(row_idx, 1, QTableWidgetItem(dt_str))
            
            self.studies_table.setItem(row_idx, 2, QTableWidgetItem(record.get('patient_name', '') or ''))
            self.studies_table.setItem(row_idx, 3, QTableWidgetItem(record.get('patient_id', '') or ''))
            self.studies_table.setItem(row_idx, 4, QTableWidgetItem(record.get('patient_birthdate', '') or ''))
            self.studies_table.setItem(row_idx, 5, QTableWidgetItem(record.get('patient_sex', '') or ''))
            
            desc = record.get('study_description', '') or ''
            self.studies_table.setItem(row_idx, 6, QTableWidgetItem(desc))
            
        self.btn_prev.setEnabled(self.current_page > 0)
        self.lbl_page.setText(f"Page {self.current_page + 1}")
        self.btn_next.setEnabled(len(self.records) == self.page_size)
            
        self.images_list.clear()
        self.btn_pacs.setEnabled(False)
            
    def on_study_selected(self):
        # Don't allow changing studies while sending
        if self.sender_thread and self.sender_thread.isRunning():
            return
            
        selected_rows = self.studies_table.selectedItems()
        if not selected_rows:
            self.images_list.clear()
            self.btn_pacs.setEnabled(False)
            self.current_patient_context = None
            return
            
        row_idx = self.studies_table.currentRow()
        record = self.records[row_idx]
        
        self.current_patient_context = {
            'patient_name': record.get('patient_name', ''),
            'patient_id': record.get('patient_id', ''),
            'patient_birthdate': record.get('patient_birthdate', ''),
            'patient_sex': record.get('patient_sex', ''),
            'accession_number': record.get('accession_number', ''),
            'study_instance_uid': record.get('study_instance_uid', ''),
            'procedure_desc': record.get('study_description', '')
        }
        
        study_prkey = record.get('study_prkey')
        self.load_images_for_study(study_prkey)
        self.btn_pacs.setEnabled(True)
        self.btn_delete.setEnabled(True)
        self.log_console.clear()
        self.progress_bar.setValue(0)
        
    def load_images_for_study(self, study_prkey):
        self.images_list.clear()
        self.current_images = database.fetch_images_for_study(study_prkey)
        
        for img in self.current_images:
            filepath = img.get('image_path_name', '')
            file_ext = os.path.splitext(filepath)[1].lower().strip('.')
            # Fallback to DB image_type if no extension
            if not file_ext:
                file_ext = img.get('image_type', '').lower()
            
            item = QListWidgetItem()
            
            if file_ext in ['jpg', 'jpeg', 'bmp', 'png']:
                icon = QIcon(filepath)
            elif file_ext == 'mp4':
                icon = QIcon.fromTheme("video-x-generic")
                if icon.isNull():
                    pixmap = QPixmap(120, 120)
                    pixmap.fill(Qt.GlobalColor.black)
                    icon = QIcon(pixmap)
            else:
                # Assume DICOM or others
                pixmap = QPixmap(120, 120)
                pixmap.fill(Qt.GlobalColor.darkBlue)
                icon = QIcon(pixmap)
                
            item.setIcon(icon)
            item.setText(os.path.basename(filepath))
            
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
            
            item.setData(Qt.ItemDataRole.UserRole, filepath)
            item.setData(Qt.ItemDataRole.UserRole + 1, file_ext)
            item.setData(Qt.ItemDataRole.UserRole + 2, img.get('series_prkey'))
            item.setData(Qt.ItemDataRole.UserRole + 3, img.get('image_prkey'))
            
            self.images_list.addItem(item)

    def append_log(self, msg, level):
        # Color code based on level
        color = "#CCCCCC" # info
        if level == "success":
            color = "#4CAF50" # green
        elif level == "error":
            color = "#F44336" # red
            
        html_msg = f'<span style="color: {color};">{msg}</span>'
        self.log_console.append(html_msg)

    def on_progress_update(self, current, total):
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)

    def on_send_finished(self, success_count, total):
        self.btn_pacs.setEnabled(True)
        self.btn_delete.setEnabled(True)
        self.btn_refresh.setEnabled(True)
        self.studies_table.setEnabled(True)
        QMessageBox.information(self, "PACS", f"Operation finished. {success_count}/{total} images sent.")

    def _delete_item_data(self, item):
        filepath = item.data(Qt.ItemDataRole.UserRole)
        image_prkey = item.data(Qt.ItemDataRole.UserRole + 3)
        
        # Delete from database
        if image_prkey:
            database.delete_image(image_prkey)
            
        # Delete from disk
        try:
            if filepath and os.path.exists(filepath):
                os.remove(filepath)
        except Exception as e:
            self.append_log(f"Error deleting file {filepath}: {str(e)}", "error")
            
        # Remove from list widget
        row = self.images_list.row(item)
        self.images_list.takeItem(row)

    def delete_selected_items(self):
        items_to_delete = []
        for i in range(self.images_list.count()):
            item = self.images_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                items_to_delete.append(item)
                
        if not items_to_delete:
            QMessageBox.information(self, "Delete", "No images selected to delete.")
            return
            
        reply = QMessageBox.question(self, "Confirm Delete", 
                                     f"Are you sure you want to delete {len(items_to_delete)} selected item(s)?\nThis will remove them from the database and disk.",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                                     
        if reply == QMessageBox.StandardButton.Yes:
            for item in items_to_delete:
                self._delete_item_data(item)
                
            QMessageBox.information(self, "Deleted", f"Successfully deleted {len(items_to_delete)} item(s).")

    def send_to_pacs(self):
        if not self.current_patient_context:
            return
            
        checked_items_data = []
        for i in range(self.images_list.count()):
            item = self.images_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                checked_items_data.append({
                    'filepath': item.data(Qt.ItemDataRole.UserRole),
                    'file_type': item.data(Qt.ItemDataRole.UserRole + 1),
                    'series_prkey': item.data(Qt.ItemDataRole.UserRole + 2)
                })
                
        if not checked_items_data:
            QMessageBox.information(self, "Send to PACS", "No images selected to send.")
            return
            
        # Lock UI
        self.btn_pacs.setEnabled(False)
        self.btn_delete.setEnabled(False)
        self.btn_refresh.setEnabled(False)
        self.studies_table.setEnabled(False)
        
        self.log_console.clear()
        self.progress_bar.setValue(0)
        self.progress_bar.setMaximum(len(checked_items_data))
        
        config = config_manager.load_config()
        dicom_cfg = config.get("dicom", {})
        
        # Start Thread
        self.sender_thread = PacsSenderThread(checked_items_data, dicom_cfg, self.current_patient_context)
        self.sender_thread.log_msg.connect(self.append_log)
        self.sender_thread.progress_update.connect(self.on_progress_update)
        self.sender_thread.finished_task.connect(self.on_send_finished)
        self.sender_thread.start()
