from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QLineEdit, QFormLayout, QMessageBox, QDialog,
    QDateEdit, QComboBox
)
from PyQt6.QtCore import Qt, QDate
import database
from ui_main import MainWindow

class CreateWorklistDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create New Exam (Worklist)")
        self.resize(400, 300)
        
        layout = QFormLayout(self)
        
        self.patient_id_input = QLineEdit()
        self.patient_name_input = QLineEdit()
        self.patient_birthdate_input = QDateEdit()
        self.patient_birthdate_input.setCalendarPopup(True)
        self.patient_birthdate_input.setDate(QDate.currentDate())
        self.patient_birthdate_input.setDisplayFormat("yyyy-MM-dd")
        
        self.patient_sex_input = QComboBox()
        self.patient_sex_input.addItems(["M", "F", "O"])
        
        self.accession_number_input = QLineEdit()
        
        self.modality_input = QComboBox()
        self.modality_input.addItems(["ES", "OT", "US", "CR", "DX", "CT", "MR"])
        self.modality_input.setCurrentText("ES")
        self.procedure_desc_input = QLineEdit()
        
        layout.addRow("Patient ID:", self.patient_id_input)
        layout.addRow("Patient Name:", self.patient_name_input)
        layout.addRow("Birthdate:", self.patient_birthdate_input)
        layout.addRow("Sex:", self.patient_sex_input)
        layout.addRow("Accession Number:", self.accession_number_input)
        layout.addRow("Modality:", self.modality_input)
        layout.addRow("Procedure Description:", self.procedure_desc_input)
        
        btn_layout = QHBoxLayout()
        self.btn_save = QPushButton("Save")
        self.btn_save.clicked.connect(self.save_data)
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_cancel)
        
        layout.addRow(btn_layout)
        
    def save_data(self):
        data = {
            "patient_id": self.patient_id_input.text() or None,
            "patient_name": self.patient_name_input.text() or None,
            "patient_birthdate": self.patient_birthdate_input.date().toString("yyyyMMdd"),
            "patient_sex": self.patient_sex_input.currentText(),
            "accession_number": self.accession_number_input.text() or None,
            "modality": self.modality_input.currentText(),
            "scheduled_procedure_step_description": self.procedure_desc_input.text() or None
        }
        
        if not data["patient_name"] or not data["patient_id"]:
            QMessageBox.warning(self, "Validation Error", "Patient ID and Name are required.")
            return
            
        success = database.insert_worklist_item(data)
        if success:
            QMessageBox.information(self, "Success", "Worklist item created successfully.")
            self.accept()
        else:
            QMessageBox.critical(self, "Database Error", "Failed to insert into worklist.")

class EditWorklistDialog(CreateWorklistDialog):
    def __init__(self, parent=None, worklist_data=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Exam (Worklist)")
        self.worklist_prkey = worklist_data['worklist_prkey']
        
        self.patient_id_input.setText(worklist_data['patient_id'])
        self.patient_name_input.setText(worklist_data['patient_name'])
        
        if worklist_data['patient_birthdate']:
            qdate = QDate.fromString(worklist_data['patient_birthdate'], "yyyyMMdd")
            if qdate.isValid():
                self.patient_birthdate_input.setDate(qdate)
                
        self.patient_sex_input.setCurrentText(worklist_data['patient_sex'])
        self.accession_number_input.setText(worklist_data['accession_number'])
        self.modality_input.setCurrentText(worklist_data['modality'])
        self.procedure_desc_input.setText(worklist_data['procedure_desc'])
        
    def save_data(self):
        data = {
            "patient_id": self.patient_id_input.text() or None,
            "patient_name": self.patient_name_input.text() or None,
            "patient_birthdate": self.patient_birthdate_input.date().toString("yyyyMMdd"),
            "patient_sex": self.patient_sex_input.currentText(),
            "accession_number": self.accession_number_input.text() or None,
            "modality": self.modality_input.currentText(),
            "scheduled_procedure_step_description": self.procedure_desc_input.text() or None
        }
        
        if not data["patient_name"] or not data["patient_id"]:
            QMessageBox.warning(self, "Validation Error", "Patient ID and Name are required.")
            return
            
        success = database.update_worklist_item(self.worklist_prkey, data)
        if success:
            QMessageBox.information(self, "Success", "Worklist item updated successfully.")
            self.accept()
        else:
            QMessageBox.critical(self, "Database Error", "Failed to update worklist.")

class WorklistTab(QWidget):
    def __init__(self):
        super().__init__()
        self.current_page = 0
        self.page_size = 100
        
        self.setup_ui()
        self.load_worklist()
        self.camera_window = None
        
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
        self.btn_refresh = QPushButton("Refresh Worklist")
        self.btn_refresh.clicked.connect(self.load_worklist)
        
        self.btn_create = QPushButton("Create Patient & Exam")
        self.btn_create.clicked.connect(self.open_create_dialog)
        
        self.btn_edit = QPushButton("Edit Exam")
        self.btn_edit.clicked.connect(self.open_edit_dialog)
        self.btn_edit.setEnabled(False)
        
        self.btn_start = QPushButton("Start Exam")
        self.btn_start.setObjectName("btn_start_exam")
        self.btn_start.clicked.connect(self.start_exam)
        self.btn_start.setEnabled(False)
        
        header_layout.addWidget(self.btn_refresh)
        header_layout.addWidget(self.btn_create)
        header_layout.addWidget(self.btn_edit)
        header_layout.addStretch()
        header_layout.addWidget(self.btn_start)
        layout.addLayout(header_layout)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "PRKEY", "Patient ID", "Patient Name", "Birthdate", "Sex", "Accession #", "Modality", "Procedure"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.itemSelectionChanged.connect(self.on_selection_changed)
        
        layout.addWidget(self.table)
        
        # Pagination and Footer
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
        
        layout.addLayout(footer_layout)
        
    def on_search(self):
        self.current_page = 0
        self.load_worklist()
        
    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self.load_worklist()
            
    def next_page(self):
        self.current_page += 1
        self.load_worklist()

    def load_worklist(self):
        self.table.setRowCount(0)
        search_text = self.search_input.text().strip()
        offset = self.current_page * self.page_size
        
        records = database.fetch_worklist(search_query=search_text, limit=self.page_size, offset=offset)
        
        for row_idx, record in enumerate(records):
            self.table.insertRow(row_idx)
            self.table.setItem(row_idx, 0, QTableWidgetItem(str(record.get('worklist_prkey', ''))))
            self.table.setItem(row_idx, 1, QTableWidgetItem(record.get('patient_id', '') or ''))
            self.table.setItem(row_idx, 2, QTableWidgetItem(record.get('patient_name', '') or ''))
            self.table.setItem(row_idx, 3, QTableWidgetItem(record.get('patient_birthdate', '') or ''))
            self.table.setItem(row_idx, 4, QTableWidgetItem(record.get('patient_sex', '') or ''))
            self.table.setItem(row_idx, 5, QTableWidgetItem(record.get('accession_number', '') or ''))
            self.table.setItem(row_idx, 6, QTableWidgetItem(record.get('modality', '') or ''))
            self.table.setItem(row_idx, 7, QTableWidgetItem(record.get('scheduled_procedure_step_description', '') or ''))
            
        self.btn_prev.setEnabled(self.current_page > 0)
        self.lbl_page.setText(f"Page {self.current_page + 1}")
        self.btn_next.setEnabled(len(records) == self.page_size)
            
    def on_selection_changed(self):
        has_selection = len(self.table.selectedItems()) > 0
        self.btn_start.setEnabled(has_selection)
        self.btn_edit.setEnabled(has_selection)
        
    def open_create_dialog(self):
        dlg = CreateWorklistDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.load_worklist()
            
    def open_edit_dialog(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            return
            
        worklist_data = {
            "worklist_prkey": self.table.item(selected_row, 0).text(),
            "patient_id": self.table.item(selected_row, 1).text(),
            "patient_name": self.table.item(selected_row, 2).text(),
            "patient_birthdate": self.table.item(selected_row, 3).text(),
            "patient_sex": self.table.item(selected_row, 4).text(),
            "accession_number": self.table.item(selected_row, 5).text(),
            "modality": self.table.item(selected_row, 6).text(),
            "procedure_desc": self.table.item(selected_row, 7).text(),
        }
        
        dlg = EditWorklistDialog(self, worklist_data)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.load_worklist()
            
    def start_exam(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            return
            
        patient_context = {
            "worklist_prkey": self.table.item(selected_row, 0).text(),
            "patient_id": self.table.item(selected_row, 1).text(),
            "patient_name": self.table.item(selected_row, 2).text(),
            "patient_birthdate": self.table.item(selected_row, 3).text(),
            "patient_sex": self.table.item(selected_row, 4).text(),
            "accession_number": self.table.item(selected_row, 5).text(),
            "modality": self.table.item(selected_row, 6).text(),
            "procedure_desc": self.table.item(selected_row, 7).text(),
        }
        
        patient_prkey = database.insert_patient_if_not_exists(patient_context)
        if patient_prkey:
            patient_context['patient_prkey'] = patient_prkey
        else:
            QMessageBox.warning(self, "Warning", "Could not link/create Patient in database.")
            
        self.camera_window = MainWindow(patient_context)
        self.camera_window.showMaximized()
        # Tab window stays open in background
