import cv2
import time
import numpy as np
from PySide6.QtCore import QThread, Signal, QMutex

# Screen capture
try:
    import mss
    HAS_MSS = True
except ImportError:
    HAS_MSS = False

class VideoThread(QThread):
    frame_signal = Signal(np.ndarray)
    
    def __init__(self, source=0):
        super().__init__()
        self.source = source
        self.running = True
        self.mutex = QMutex()
        self.cap = None
        self.sct = None
        self.mode = "webcam"  # "webcam", "file", "screen"
        self.screen_region = None  # (x, y, width, height) for screen capture

    def set_source(self, source):
        self.mutex.lock()
        self.source = source
        if self.cap:
            self.cap.release()
            self.cap = None
        self.mode = "webcam" if isinstance(source, int) else "file"
        self.mutex.unlock()

    def set_screen_mode(self, region=None):
        """
        Switch to screen capture mode.
        region: (x, y, width, height) or None for full screen
        """
        self.mutex.lock()
        self.mode = "screen"
        self.screen_region = region
        if self.cap:
            self.cap.release()
            self.cap = None
        if HAS_MSS and self.sct is None:
            self.sct = mss.mss()
        self.mutex.unlock()

    def set_screen_region(self, x, y, w, h):
        """Update the screen capture region"""
        self.mutex.lock()
        self.screen_region = {"left": x, "top": y, "width": w, "height": h}
        self.mutex.unlock()

    def run(self):
        while self.running:
            self.mutex.lock()
            mode = self.mode
            self.mutex.unlock()

            if mode == "screen":
                frame = self._capture_screen()
            else:
                frame = self._capture_camera()

            if frame is not None:
                self.frame_signal.emit(frame)
            
            time.sleep(1/30)  # ~30 FPS

    def _capture_camera(self):
        self.mutex.lock()
        if self.cap is None:
            self.cap = cv2.VideoCapture(self.source)
        
        ret, frame = self.cap.read()
        self.mutex.unlock()

        if ret:
            return frame
        else:
            # Loop video file
            if isinstance(self.source, str):
                self.mutex.lock()
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                self.mutex.unlock()
            return None

    def _capture_screen(self):
        if not HAS_MSS:
            # Fallback: return black frame with error text
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(frame, "MSS not installed!", (50, 240), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            return frame

        self.mutex.lock()
        if self.sct is None:
            self.sct = mss.mss()
        
        if self.screen_region:
            monitor = self.screen_region
        else:
            # Full primary screen
            monitor = self.sct.monitors[1]
        self.mutex.unlock()

        try:
            screenshot = self.sct.grab(monitor)
            # Convert to numpy array (BGRA -> BGR)
            frame = np.array(screenshot)
            frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
            return frame
        except Exception as e:
            print(f"Screen capture error: {e}")
            return None

    def stop(self):
        self.running = False
        self.wait()
        if self.cap:
            self.cap.release()
        if self.sct:
            self.sct.close()
