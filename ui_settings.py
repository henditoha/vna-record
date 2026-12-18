from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QLineEdit, QFormLayout, QMessageBox, QGroupBox, QScrollArea, QFileDialog
)
from PyQt6.QtCore import Qt
import config_manager
import database

class SettingsTab(QWidget):
    def __init__(self):
        super().__init__()
        self.config = config_manager.load_config()
        self.setup_ui()
        self.populate_fields()
        
    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # Use a Scroll Area in case the settings get too long
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        
        scroll_content = QWidget()
        layout = QVBoxLayout(scroll_content)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)
        
        # 1. Local Settings
        local_group = QGroupBox("Local Settings")
        local_layout = QFormLayout()
        self.inp_hospital = QLineEdit()
        self.inp_local_ip = QLineEdit()
        self.inp_local_port = QLineEdit()
        self.inp_local_aet = QLineEdit()
        local_layout.addRow("Hospital Name:", self.inp_hospital)
        local_layout.addRow("Local IP:", self.inp_local_ip)
        local_layout.addRow("Local Port:", self.inp_local_port)
        local_layout.addRow("Local AE Title:", self.inp_local_aet)
        local_group.setLayout(local_layout)
        layout.addWidget(local_group)
        
        # 2. Worklist Receiver Settings
        wl_group = QGroupBox("Worklist Receiver (HL7 ORM / DMWL) Settings")
        wl_layout = QFormLayout()
        self.inp_wl_ip = QLineEdit()
        self.inp_wl_port = QLineEdit()
        self.inp_wl_aet = QLineEdit()
        wl_layout.addRow("Receiver IP (e.g. 0.0.0.0):", self.inp_wl_ip)
        wl_layout.addRow("Receiver Port (e.g. 2575):", self.inp_wl_port)
        wl_layout.addRow("Receiver AE Title:", self.inp_wl_aet)
        wl_group.setLayout(wl_layout)
        layout.addWidget(wl_group)
        
        # 3. DICOM Storage (PACS) Settings
        pacs_group = QGroupBox("DICOM Storage (PACS) Settings")
        pacs_layout = QFormLayout()
        self.inp_pacs_ip = QLineEdit()
        self.inp_pacs_port = QLineEdit()
        self.inp_pacs_aet = QLineEdit()
        pacs_layout.addRow("PACS IP Address:", self.inp_pacs_ip)
        pacs_layout.addRow("PACS Port:", self.inp_pacs_port)
        pacs_layout.addRow("PACS AE Title:", self.inp_pacs_aet)
        pacs_group.setLayout(pacs_layout)
        layout.addWidget(pacs_group)
        
        # 4. Database Settings
        db_group = QGroupBox("Database Settings")
        db_layout = QFormLayout()
        self.inp_db_host = QLineEdit()
        self.inp_db_port = QLineEdit()
        self.inp_db_name = QLineEdit()
        self.inp_db_user = QLineEdit()
        self.inp_db_pass = QLineEdit()
        self.inp_db_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.inp_db_pass.setPlaceholderText("Leave blank to use DB_PASSWORD env var")
        
        db_layout.addRow("DB Host:", self.inp_db_host)
        db_layout.addRow("DB Port:", self.inp_db_port)
        db_layout.addRow("DB Name:", self.inp_db_name)
        db_layout.addRow("DB User:", self.inp_db_user)
        db_layout.addRow("DB Password:", self.inp_db_pass)
        db_group.setLayout(db_layout)
        layout.addWidget(db_group)
        
        # 5. Storage Settings
        storage_group = QGroupBox("Storage Settings")
        storage_layout = QFormLayout()
        
        self.inp_images_dir = QLineEdit()
        btn_pick_images = QPushButton("Browse...")
        btn_pick_images.clicked.connect(lambda: self.pick_directory(self.inp_images_dir))
        img_layout = QHBoxLayout()
        img_layout.addWidget(self.inp_images_dir)
        img_layout.addWidget(btn_pick_images)
        
        self.inp_video_dir = QLineEdit()
        btn_pick_video = QPushButton("Browse...")
        btn_pick_video.clicked.connect(lambda: self.pick_directory(self.inp_video_dir))
        vid_layout = QHBoxLayout()
        vid_layout.addWidget(self.inp_video_dir)
        vid_layout.addWidget(btn_pick_video)
        
        storage_layout.addRow("Images Directory:", img_layout)
        storage_layout.addRow("Video Directory:", vid_layout)
        storage_group.setLayout(storage_layout)
        layout.addWidget(storage_group)
        
        layout.addStretch()
        scroll.setWidget(scroll_content)
        main_layout.addWidget(scroll)
        
        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.btn_save = QPushButton("Save Settings")
        self.btn_save.setObjectName("btn_start_exam") # Green button
        self.btn_save.clicked.connect(self.save_settings)
        
        btn_layout.addWidget(self.btn_save)
        main_layout.addLayout(btn_layout)
        
    def pick_directory(self, line_edit):
        folder = QFileDialog.getExistingDirectory(self, "Select Directory", line_edit.text())
        if folder:
            line_edit.setText(folder)
            
    def populate_fields(self):
        # Local
        local = self.config.get('local', {})
        self.inp_hospital.setText(local.get('hospital_name', ''))
        self.inp_local_ip.setText(local.get('local_ip', '127.0.0.1'))
        self.inp_local_port.setText(str(local.get('local_port', 104)))
        self.inp_local_aet.setText(local.get('local_aet', 'EKA_RECORD'))
        
        # Worklist Receiver
        wl = self.config.get('worklist', {})
        self.inp_wl_ip.setText(wl.get('worklist_ip', '0.0.0.0'))
        self.inp_wl_port.setText(str(wl.get('worklist_port', 2575)))
        self.inp_wl_aet.setText(wl.get('worklist_aet', 'WORKLIST_SCP'))
        
        # PACS
        pacs = self.config.get('dicom', {})
        self.inp_pacs_ip.setText(pacs.get('pacs_ip', '127.0.0.1'))
        self.inp_pacs_port.setText(str(pacs.get('pacs_port', 4242)))
        self.inp_pacs_aet.setText(pacs.get('pacs_aet', 'ORTHANC'))
        
        # DB
        db = self.config.get('database', {})
        self.inp_db_host.setText(db.get('host', '127.0.0.1'))
        self.inp_db_port.setText(str(db.get('port', 5432)))
        self.inp_db_name.setText(db.get('dbname', 'redix'))
        self.inp_db_user.setText(db.get('user', 'redix_user'))
        self.inp_db_pass.setText(db.get('password', ''))
        
        # Storage
        storage = self.config.get('storage', {})
        self.inp_images_dir.setText(storage.get('images_dir', 'images'))
        self.inp_video_dir.setText(storage.get('video_dir', 'video'))
        
    def save_settings(self):
        # Initialize dicts if missing
        for key in ['local', 'worklist', 'dicom', 'database', 'storage']:
            if key not in self.config:
                self.config[key] = {}
                
        # Local
        self.config['local']['hospital_name'] = self.inp_hospital.text()
        self.config['local']['local_ip'] = self.inp_local_ip.text()
        self.config['local']['local_port'] = int(self.inp_local_port.text() or 104)
        self.config['local']['local_aet'] = self.inp_local_aet.text()
        
        # Worklist Receiver
        self.config['worklist']['worklist_ip'] = self.inp_wl_ip.text()
        self.config['worklist']['worklist_port'] = int(self.inp_wl_port.text() or 2575)
        self.config['worklist']['worklist_aet'] = self.inp_wl_aet.text()
        
        # PACS
        self.config['dicom']['pacs_ip'] = self.inp_pacs_ip.text()
        self.config['dicom']['pacs_port'] = int(self.inp_pacs_port.text() or 4242)
        self.config['dicom']['pacs_aet'] = self.inp_pacs_aet.text()
        
        # DB
        self.config['database']['host'] = self.inp_db_host.text()
        self.config['database']['port'] = self.inp_db_port.text()
        self.config['database']['dbname'] = self.inp_db_name.text()
        self.config['database']['user'] = self.inp_db_user.text()
        self.config['database']['password'] = self.inp_db_pass.text()
        
        # Storage
        self.config['storage']['images_dir'] = self.inp_images_dir.text() or "images"
        self.config['storage']['video_dir'] = self.inp_video_dir.text() or "video"
        
        if config_manager.save_config(self.config):
            QMessageBox.information(self, "Success", "Settings saved successfully! Some changes (like Receiver Ports) require restarting the application to take effect.")
        else:
            QMessageBox.critical(self, "Error", "Failed to save settings.")
