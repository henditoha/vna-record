from PyQt6.QtWidgets import QMainWindow, QTabWidget, QVBoxLayout, QWidget, QPushButton
from PyQt6.QtGui import QIcon

from ui_worklist import WorklistTab
from ui_exam_list import ExamListTab
from ui_settings import SettingsTab
import config_manager
from signals import global_signals
import styles

class AppMainWindow(QMainWindow):
    def __init__(self, user_role="admin"):
        super().__init__()
        self.user_role = user_role
        
        # Load local settings for hospital name
        config = config_manager.load_config()
        hospital_name = config.get("local", {}).get("hospital_name", "Eka Hospital")
        self.setWindowTitle(f"Eka Record - {hospital_name} ({self.user_role.capitalize()})")
        self.resize(1100, 750)
        
        self.setup_ui()
        
    def setup_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        
        layout = QVBoxLayout(main_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True) # Cleaner look for modern UI
        
        # Theme Toggle Button in Corner
        self.btn_theme = QPushButton("☀" if styles.get_current_theme_name() == "dark" else "🌙")
        self.btn_theme.setToolTip("Toggle Light/Dark Theme")
        self.btn_theme.setFixedWidth(40)
        self.btn_theme.clicked.connect(self.toggle_app_theme)
        self.tabs.setCornerWidget(self.btn_theme)
        
        # Tab 1: Worklist
        self.worklist_tab = WorklistTab()
        self.tabs.addTab(self.worklist_tab, "Worklist")
        
        # Tab 2: Exam List
        self.exam_list_tab = ExamListTab()
        self.tabs.addTab(self.exam_list_tab, "Exam List")
        
        # Tab 3: Settings
        if self.user_role.lower() == "admin":
            self.settings_tab = SettingsTab()
            self.tabs.addTab(self.settings_tab, "Settings")
        
        # Update specific tabs when selected
        self.tabs.currentChanged.connect(self.on_tab_changed)
        
        layout.addWidget(self.tabs)
        
        # Add Status Bar for notifications
        self.statusBar().showMessage("Ready")
        
        # Connect HL7 global signal
        global_signals.hl7_data_received.connect(self.on_hl7_received)
        
    def on_hl7_received(self, patient_name):
        # Show notification in status bar for 5 seconds
        self.statusBar().showMessage(f"New Worklist Data Received: {patient_name}", 5000)
        # Reload worklist if we are on the worklist tab (index 0)
        if self.tabs.currentIndex() == 0:
            self.worklist_tab.load_worklist()
            
    def on_tab_changed(self, index):
        # Refresh lists dynamically when switching tabs
        if index == 0:
            self.worklist_tab.load_worklist()
        elif index == 1:
            self.exam_list_tab.load_studies()

    def toggle_app_theme(self):
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance()
        styles.toggle_theme(app, lambda new_theme: self.btn_theme.setText("☀" if new_theme == "dark" else "🌙"))

    def closeEvent(self, event):
        if hasattr(self.worklist_tab, 'camera_window') and self.worklist_tab.camera_window and self.worklist_tab.camera_window.isVisible():
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Warning", "Harap tutup Exam Viewer terlebih dahulu sebelum keluar dari aplikasi.")
            event.ignore()
        else:
            event.accept()
