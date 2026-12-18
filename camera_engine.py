import cv2
import time
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QImage
import datetime
import os
import config_manager

class CameraEngine(QThread):
    # Signals to communicate with the main UI
    frame_ready = pyqtSignal(QImage)
    error_occurred = pyqtSignal(str)
    file_saved = pyqtSignal(str, str) # filepath, format (jpg, bmp, dcm, mp4)

    def __init__(self):
        super().__init__()
        self.camera_index = 0
        self.resolution = (1920, 1080)
        self.fps = 30
        self.running = False
        self.recording = False
        self.capture = None
        self.video_writer = None
        self.video_filename = None
        self.take_snapshot_flag = False
        self.snapshot_format = 'jpg'
        
        config = config_manager.load_config()
        storage = config.get("storage", {})
        self.video_dir = storage.get("video_dir", "video")
        self.images_dir = storage.get("images_dir", "images")

    def set_camera(self, index, resolution, fps):
        self.camera_index = index
        self.resolution = resolution
        self.fps = fps

    def start_preview(self):
        self.running = True
        self.start()

    def stop_preview(self):
        self.running = False
        self.wait()

    def start_recording(self):
        if not self.running:
            return
        
        os.makedirs(self.video_dir, exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.video_filename = os.path.join(self.video_dir, f"capture_{timestamp}.mp4")
        
        # Use mp4v (MPEG-4 Part 2) codec which is built-in to OpenCV
        # and doesn't require downloading external OpenH264 DLLs.
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        
        actual_width = int(self.capture.get(cv2.CAP_PROP_FRAME_WIDTH)) if self.capture else self.resolution[0]
        actual_height = int(self.capture.get(cv2.CAP_PROP_FRAME_HEIGHT)) if self.capture else self.resolution[1]
        
        self.video_writer = cv2.VideoWriter(self.video_filename, fourcc, self.fps, (actual_width, actual_height))
        self.recording = True

    def stop_recording(self):
        self.recording = False
        if self.video_writer:
            self.video_writer.release()
            self.video_writer = None
            if self.video_filename:
                self.file_saved.emit(self.video_filename, 'mp4')

    def take_snapshot(self, format_type='jpg'):
        self.snapshot_format = format_type
        self.take_snapshot_flag = True

    def run(self):
        # Use DirectShow (CAP_DSHOW) for much faster camera startup on Windows
        self.capture = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
        
        if not self.capture.isOpened():
            self.error_occurred.emit(f"Could not open camera {self.camera_index}")
            return

        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
        self.capture.set(cv2.CAP_PROP_FPS, self.fps)

        while self.running:
            ret, frame = self.capture.read()
            if not ret:
                self.error_occurred.emit("Failed to grab frame. Camera might have been disconnected.")
                break

            # Handle Snapshot
            if self.take_snapshot_flag:
                os.makedirs(self.images_dir, exist_ok=True)
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                
                # Use JPG as base for DCM, else use requested format
                ext = 'jpg' if self.snapshot_format == 'dcm' else self.snapshot_format
                filename = os.path.join(self.images_dir, f"snapshot_{timestamp}.{ext}")
                
                cv2.imwrite(filename, frame)
                self.file_saved.emit(filename, self.snapshot_format)
                self.take_snapshot_flag = False

            # Handle Recording
            if self.recording and self.video_writer:
                self.video_writer.write(frame)

            # Convert frame for PyQt6 display
            rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_image.shape
            bytes_per_line = ch * w
            
            # MUST use .copy() to prevent segfaults when memory is freed/GC'd in the background thread
            q_img = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format.Format_RGB888).copy()
            
            self.frame_ready.emit(q_img)
            QThread.msleep(int(1000 / (self.fps + 5)))

        self.capture.release()
        if self.video_writer:
            self.video_writer.release()
            self.video_writer = None
            if self.video_filename:
                self.file_saved.emit(self.video_filename, 'mp4')
