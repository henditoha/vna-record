from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QComboBox, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QImage
from pygrabber.dshow_graph import FilterGraph
import sys
import uuid
from datetime import datetime

import database
from camera_engine import CameraEngine
import dicom_utils

START_RECORDING_TEXT = "Start Recording"

class MainWindow(QMainWindow):
    def __init__(self, patient_context=None):
        super().__init__()
        self.setWindowTitle("Eka Record - Camera")
        self.resize(1000, 700)
        
        self.patient_context = patient_context
        self.study_prkey = None
        self.series_prkey = None
        
        if self.patient_context:
            self.setWindowTitle(f"Eka Record - Patient: {self.patient_context.get('patient_name')} ({self.patient_context.get('patient_id')})")
            self.setup_study_and_series()
            
        self.engine = CameraEngine()
        self.engine.frame_ready.connect(self.update_image)
        self.engine.error_occurred.connect(self.show_error)
        self.engine.file_saved.connect(self.on_file_saved)
        
        self.setup_ui()
        self.populate_cameras()
        
    def setup_study_and_series(self):
        # Create Study
        study_uid = str(uuid.uuid4())
        study_data = {
            "study_instance_uid": study_uid,
            "study_date": datetime.now().strftime("%Y%m%d"),
            "study_time": datetime.now().strftime("%H%M%S"),
            "study_description": self.patient_context.get('procedure_desc', 'Exam'),
            "accession_number": self.patient_context.get('accession_number', ''),
            "patient_prkey": self.patient_context.get('patient_prkey'),
            "series_in_study": "0",
            "images_in_study": "0",
            "study_path": "", # Can be updated later
        }
        self.study_prkey = database.insert_study(study_data)
        
        # Create Series
        series_uid = str(uuid.uuid4())
        series_data = {
            "series_instance_uid": series_uid,
            "series_date": datetime.now().strftime("%Y%m%d"),
            "series_time": datetime.now().strftime("%H%M%S"),
            "modality": self.patient_context.get('modality', 'US'),
            "study_instance_uid": study_uid,
            "study_prkey": self.study_prkey,
            "images_in_series": 0,
            "localizer_instance_uid": "",
            "series_path": "",
        }
        self.series_prkey = database.insert_series(series_data)

    def setup_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        
        main_layout = QVBoxLayout(main_widget)
        
        # 1. Video Preview Area
        self.video_label = QLabel("No Camera Feed")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setStyleSheet("background-color: black; color: white;")
        self.video_label.setMinimumSize(640, 480)
        
        main_layout.addWidget(self.video_label, stretch=1)
        
        # 2. Controls Area
        controls_layout = QHBoxLayout()
        
        self.camera_combo = QComboBox()
        controls_layout.addWidget(QLabel("Camera:"))
        controls_layout.addWidget(self.camera_combo)
        
        self.res_combo = QComboBox()
        self.res_combo.addItems(["1920x1080", "1280x720", "640x480"])
        controls_layout.addWidget(QLabel("Resolution:"))
        controls_layout.addWidget(self.res_combo)
        
        self.fps_combo = QComboBox()
        self.fps_combo.addItems(["30", "60", "24"])
        controls_layout.addWidget(QLabel("FPS:"))
        controls_layout.addWidget(self.fps_combo)
        
        # Snapshot Format
        self.format_combo = QComboBox()
        self.format_combo.addItems(["JPG", "BMP", "DCM"])
        controls_layout.addWidget(QLabel("Format:"))
        controls_layout.addWidget(self.format_combo)
        
        main_layout.addLayout(controls_layout)
        
        # 3. Action Buttons
        buttons_layout = QHBoxLayout()
        
        self.btn_preview = QPushButton("Start Preview")
        self.btn_preview.clicked.connect(self.toggle_preview)
        
        self.btn_record = QPushButton(START_RECORDING_TEXT)
        self.btn_record.clicked.connect(self.toggle_recording)
        self.btn_record.setEnabled(False)
        
        self.btn_snapshot = QPushButton("Snapshot")
        self.btn_snapshot.clicked.connect(self.take_snapshot)
        self.btn_snapshot.setEnabled(False)
        
        buttons_layout.addWidget(self.btn_preview)
        buttons_layout.addWidget(self.btn_record)
        buttons_layout.addWidget(self.btn_snapshot)
        
        main_layout.addLayout(buttons_layout)
        
    def populate_cameras(self):
        try:
            graph = FilterGraph()
            devices = graph.get_input_devices()
            if not devices:
                self.camera_combo.addItem("Default Camera 0", 0)
            else:
                for index, device_name in enumerate(devices):
                    self.camera_combo.addItem(device_name, index)
        except Exception:
            self.camera_combo.addItem("Default Camera 0", 0)
            
    def toggle_preview(self):
        if not self.engine.running:
            camera_index = self.camera_combo.currentData()
            if camera_index is None: camera_index = 0
                
            res_str = self.res_combo.currentText().split('x')
            resolution = (int(res_str[0]), int(res_str[1]))
            fps = int(self.fps_combo.currentText())
            
            self.engine.set_camera(camera_index, resolution, fps)
            self.engine.start_preview()
            
            self.btn_preview.setText("Stop Preview")
            self.btn_record.setEnabled(True)
            self.btn_snapshot.setEnabled(True)
            self.camera_combo.setEnabled(False)
            self.res_combo.setEnabled(False)
            self.fps_combo.setEnabled(False)
        else:
            self.engine.stop_preview()
            self.btn_preview.setText("Start Preview")
            self.btn_record.setEnabled(False)
            self.btn_record.setText(START_RECORDING_TEXT)
            self.btn_snapshot.setEnabled(False)
            self.camera_combo.setEnabled(True)
            self.res_combo.setEnabled(True)
            self.fps_combo.setEnabled(True)
            self.video_label.setText("Camera Stopped")
            
    def toggle_recording(self):
        if not self.engine.recording:
            self.engine.start_recording()
            self.btn_record.setText("Stop Recording")
            self.btn_record.setStyleSheet("background-color: red; color: white;")
        else:
            self.engine.stop_recording()
            self.btn_record.setText(START_RECORDING_TEXT)
            self.btn_record.setStyleSheet("")
            
    def take_snapshot(self):
        file_format = self.format_combo.currentText().lower()
        self.engine.take_snapshot(file_format)
        self.statusBar().showMessage(f"Snapshot taken ({file_format.upper()})!", 2000)
        
    def update_image(self, q_img):
        pixmap = QPixmap.fromImage(q_img)
        scaled_pixmap = pixmap.scaled(
            self.video_label.size(), 
            Qt.AspectRatioMode.KeepAspectRatio, 
            Qt.TransformationMode.SmoothTransformation
        )
        self.video_label.setPixmap(scaled_pixmap)
        
    def show_error(self, message):
        self.toggle_preview()
        QMessageBox.critical(self, "Camera Error", message)
        
    def on_file_saved(self, filepath, file_type):
        """Called when camera_engine finishes saving a file (image or video)."""
        self.statusBar().showMessage(f"Saved {filepath}", 3000)
        
        if not self.series_prkey:
            return # No patient context, don't insert to DB
            
        # Convert to DICOM if DCM was requested and it's an image
        if file_type == "dcm":
            try:
                filepath = dicom_utils.convert_to_dicom(filepath, self.patient_context)
            except Exception as e:
                QMessageBox.warning(self, "DCM Error", f"Failed to create DICOM: {e}")
                return

        sop_instance_uid = str(uuid.uuid4())
        image_data = {
            "sop_instance_uid": sop_instance_uid,
            "sop_class_uid": "1.2.840.10008.5.1.4.1.1.7", # Secondary Capture
            "image_type": file_type,
            "image_date": datetime.now().strftime("%Y%m%d"),
            "image_time": datetime.now().strftime("%H%M%S"),
            "image_path_name": filepath,
            "patient_id": self.patient_context.get("patient_id"),
            "series_prkey": self.series_prkey
        }
        database.insert_image(image_data)
        
    def closeEvent(self, event):
        if self.engine.running:
            self.engine.stop_preview()
        event.accept()
