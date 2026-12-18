from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QLineEdit, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt
import database
import styles

class LoginDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Login - Eka Record")
        self.setFixedSize(300, 230)
        self.role = None
        
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        
        # Theme Toggle Button
        top_layout = QHBoxLayout()
        top_layout.addStretch()
        self.btn_theme = QPushButton("☀" if styles.get_current_theme_name() == "dark" else "🌙")
        self.btn_theme.setFixedWidth(40)
        self.btn_theme.setToolTip("Toggle Light/Dark Theme")
        self.btn_theme.clicked.connect(self.toggle_app_theme)
        top_layout.addWidget(self.btn_theme)
        layout.addLayout(top_layout)
        
        title_label = QLabel("Welcome to Eka Record")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(title_label)
        
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        layout.addWidget(self.username_input)
        
        # Password field with toggle button
        pw_layout = QHBoxLayout()
        pw_layout.setContentsMargins(0, 0, 0, 0)
        pw_layout.setSpacing(5)
        
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        pw_layout.addWidget(self.password_input)
        
        self.btn_toggle_pw = QPushButton("🙈")
        self.btn_toggle_pw.setFixedWidth(30)
        self.btn_toggle_pw.setToolTip("Show Password")
        self.btn_toggle_pw.clicked.connect(self.toggle_password_visibility)
        pw_layout.addWidget(self.btn_toggle_pw)
        
        layout.addLayout(pw_layout)
        
        self.btn_login = QPushButton("Login")
        self.btn_login.clicked.connect(self.handle_login)
        self.btn_login.setDefault(True)
        layout.addWidget(self.btn_login)
        
    def toggle_password_visibility(self):
        if self.password_input.echoMode() == QLineEdit.EchoMode.Password:
            self.password_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.btn_toggle_pw.setText("👁")
            self.btn_toggle_pw.setToolTip("Hide Password")
        else:
            self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.btn_toggle_pw.setText("🙈")
            self.btn_toggle_pw.setToolTip("Show Password")

    def toggle_app_theme(self):
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance()
        styles.toggle_theme(app, lambda new_theme: self.btn_theme.setText("☀" if new_theme == "dark" else "🌙"))

    def handle_login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text().strip()
        
        if not username or not password:
            QMessageBox.warning(self, "Error", "Please enter both username and password.")
            return
            
        role = database.authenticate_user(username, password)
        if role:
            self.role = role
            self.accept()
        else:
            QMessageBox.critical(self, "Error", "Invalid username or password.")
