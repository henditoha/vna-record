import sys
import os
import ctypes
import logging
import threading
from PyQt6.QtWidgets import QApplication, QDialog
from PyQt6.QtGui import QIcon
from ui_app import AppMainWindow
from ui_login import LoginDialog
from hl7_listener import start_hl7_listener
import styles
import database

def main():
    # Set App ID so Windows Taskbar groups it correctly and shows our custom icon
    try:
        myappid = 'eka.record.app.1.0'
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        pass

    app = QApplication(sys.argv)
    
    # Set global application icon
    logo_path = os.path.join(os.path.dirname(__file__), "assets", "icon.ico")
    if not os.path.exists(logo_path):
        # Fallback if assets/icon.ico is missing
        logo_path = r"C:\Users\hendi\.gemini\antigravity-ide\brain\6c067881-fb88-4cff-8d5e-1951e4e8c29d\eka_record_logo_1789100613742.jpg"
        
    if os.path.exists(logo_path):
        app.setWindowIcon(QIcon(logo_path))
        
    app.setStyleSheet(styles.get_theme_stylesheet())
    
    # Initialize Database
    database.setup_database()
    
    # Show Login
    login_dialog = LoginDialog()
    if login_dialog.exec() != QDialog.DialogCode.Accepted:
        sys.exit(0)
        
    user_role = login_dialog.role
    
    # Start HL7 Listener Thread
    start_hl7_listener()
    
    main_window = AppMainWindow(user_role=user_role)
    main_window.showMaximized()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
