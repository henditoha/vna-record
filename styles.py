# A modern, dark-themed, and colorful premium QSS stylesheet
# Primary color: #2196F3 (Blue)
# Background: #1E1E1E (Dark Gray)
# Surfaces: #2D2D30 (Lighter Gray)
# Text: #FFFFFF (White)
# Borders: #3F3F46
# Borders: #3F3F46

DARK_THEME = """
QWidget {
    background-color: #1E1E1E;
    color: #FFFFFF;
    font-family: 'Segoe UI', 'Helvetica Neue', sans-serif;
    font-size: 10pt;
}

/* Tab Widget Styling */
QTabWidget::pane {
    border: 1px solid #3F3F46;
    border-radius: 4px;
    background: #2D2D30;
    margin-top: -1px;
}

QTabBar::tab {
    background: #1E1E1E;
    color: #A0A0A0;
    padding: 10px 20px;
    border: 1px solid transparent;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}

QTabBar::tab:hover {
    background: #3E3E42;
    color: #FFFFFF;
}

QTabBar::tab:selected {
    background: #2D2D30;
    color: #2196F3;
    border: 1px solid #3F3F46;
    border-bottom-color: #2D2D30;
    font-weight: bold;
}

/* Unique, Eye-catching Button Styling */
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00d2ff, stop:1 #3a7bd5);
    color: white;
    border: 1px solid rgba(255, 255, 255, 0.3);
    border-radius: 16px; /* Pill-shaped */
    padding: 6px 20px;
    font-weight: 800;
    font-size: 11pt;
    text-transform: uppercase; /* Distinctive look */
}

QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3a7bd5, stop:1 #00d2ff);
    border: 1px solid rgba(255, 255, 255, 0.6);
}

QPushButton:pressed {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #005c99, stop:1 #1e4b8a);
}

QPushButton:disabled {
    background: #3A3A3C;
    color: #636366;
    border: 1px solid #2C2C2E;
}

/* Action/Success Buttons (e.g. Start Exam) */
QPushButton#btn_start_exam, QPushButton#btn_success {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #11998e, stop:1 #38ef7d);
    color: #002200; /* Dark text for contrast against bright green */
}

QPushButton#btn_start_exam:hover, QPushButton#btn_success:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #38ef7d, stop:1 #11998e);
    border: 1px solid rgba(255, 255, 255, 0.8);
}

/* Danger Buttons (e.g. Stop Recording) */
QPushButton#btn_danger {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff416c, stop:1 #ff4b2b);
    color: white;
}

QPushButton#btn_danger:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff4b2b, stop:1 #ff416c);
    border: 1px solid rgba(255, 255, 255, 0.8);
}

/* Inputs and Comboboxes */
QLineEdit, QComboBox {
    background-color: #3E3E42;
    border: 1px solid #555555;
    border-radius: 4px;
    padding: 6px;
    color: #FFFFFF;
}

QLineEdit:focus, QComboBox:focus {
    border: 1px solid #2196F3;
}

/* Table Widget */
QTableWidget {
    background-color: #2D2D30;
    alternate-background-color: #252526;
    gridline-color: #3F3F46;
    border: 1px solid #3F3F46;
    border-radius: 4px;
    selection-background-color: #2196F3;
    selection-color: white;
}

QHeaderView::section {
    background-color: #333337;
    color: #FFFFFF;
    padding: 6px;
    border: 1px solid #3F3F46;
    font-weight: bold;
}

QScrollBar:vertical {
    background: #1E1E1E;
    width: 14px;
    margin: 0px 0px 0px 0px;
}
QScrollBar::handle:vertical {
    background: #555555;
    min-height: 20px;
    border-radius: 7px;
    margin: 2px;
}
QScrollBar::handle:vertical:hover {
    background: #777777;
}
"""

LIGHT_THEME = """
QWidget {
    background-color: #F5F5F5;
    color: #212121;
    font-family: 'Segoe UI', 'Helvetica Neue', sans-serif;
    font-size: 10pt;
}

/* Tab Widget Styling */
QTabWidget::pane {
    border: 1px solid #E0E0E0;
    border-radius: 4px;
    background: #FFFFFF;
    margin-top: -1px;
}

QTabBar::tab {
    background: #F5F5F5;
    color: #757575;
    padding: 10px 20px;
    border: 1px solid transparent;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}

QTabBar::tab:hover {
    background: #EEEEEE;
    color: #212121;
}

QTabBar::tab:selected {
    background: #FFFFFF;
    color: #1976D2;
    border: 1px solid #E0E0E0;
    border-bottom-color: #FFFFFF;
    font-weight: bold;
}

/* Unique, Eye-catching Button Styling */
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00d2ff, stop:1 #3a7bd5);
    color: white;
    border: 1px solid rgba(0, 0, 0, 0.1);
    border-radius: 16px; /* Pill-shaped */
    padding: 6px 20px;
    font-weight: 800;
    font-size: 11pt;
    text-transform: uppercase;
}

QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3a7bd5, stop:1 #00d2ff);
    border: 1px solid rgba(0, 0, 0, 0.2);
}

QPushButton:pressed {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #005c99, stop:1 #1e4b8a);
}

QPushButton:disabled {
    background: #E0E0E0;
    color: #9E9E9E;
    border: 1px solid #BDBDBD;
}

/* Action/Success Buttons (e.g. Start Exam) */
QPushButton#btn_start_exam, QPushButton#btn_success {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #11998e, stop:1 #38ef7d);
    color: #002200;
}

QPushButton#btn_start_exam:hover, QPushButton#btn_success:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #38ef7d, stop:1 #11998e);
}

/* Danger Buttons (e.g. Stop Recording) */
QPushButton#btn_danger {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff416c, stop:1 #ff4b2b);
    color: white;
}

QPushButton#btn_danger:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff4b2b, stop:1 #ff416c);
}

/* Inputs and Comboboxes */
QLineEdit, QComboBox {
    background-color: #FAFAFA;
    border: 1px solid #BDBDBD;
    border-radius: 4px;
    padding: 6px;
    color: #212121;
}

QLineEdit:focus, QComboBox:focus {
    border: 1px solid #1976D2;
    background-color: #FFFFFF;
}

/* Table Widget */
QTableWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F5F5F5;
    border: 1px solid #E0E0E0;
    border-radius: 4px;
    color: #212121;
    gridline-color: #E0E0E0;
}

QHeaderView::section {
    background-color: #EEEEEE;
    color: #424242;
    padding: 8px;
    border: none;
    border-right: 1px solid #E0E0E0;
    border-bottom: 1px solid #E0E0E0;
    font-weight: bold;
}

QTableWidget::item:selected {
    background-color: rgba(25, 118, 210, 0.2);
    color: #212121;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: #F5F5F5;
    width: 14px;
    margin: 0px 0px 0px 0px;
}
QScrollBar::handle:vertical {
    background: #BDBDBD;
    min-height: 20px;
    border-radius: 7px;
    margin: 2px;
}
QScrollBar::handle:vertical:hover {
    background: #9E9E9E;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

/* Tooltips */
QToolTip {
    background-color: #E0E0E0;
    color: #212121;
    border: 1px solid #BDBDBD;
    padding: 4px;
    border-radius: 4px;
}
"""

import config_manager

def get_current_theme_name():
    config = config_manager.load_config()
    return config.get("appearance", {}).get("theme", "dark")

def get_theme_stylesheet():
    theme = get_current_theme_name()
    return LIGHT_THEME if theme == "light" else DARK_THEME

def toggle_theme(app, update_callback=None):
    config = config_manager.load_config()
    current = config.get("appearance", {}).get("theme", "dark")
    
    new_theme = "light" if current == "dark" else "dark"
    if "appearance" not in config:
        config["appearance"] = {}
    config["appearance"]["theme"] = new_theme
    
    config_manager.save_config(config)
    app.setStyleSheet(get_theme_stylesheet())
    
    if update_callback:
        update_callback(new_theme)

