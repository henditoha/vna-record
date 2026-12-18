from PyQt6.QtCore import QObject, pyqtSignal

class AppSignals(QObject):
    hl7_data_received = pyqtSignal(str) # patient name

# Global instance to be used across threads
global_signals = AppSignals()
