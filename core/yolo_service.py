import time
import random
from PySide6.QtCore import QThread, Signal
import numpy as np

# Try importing ultralytics, handle failure
try:
    from ultralytics import YOLO
    HAS_YOLO = True
except ImportError:
    HAS_YOLO = False

class DetectionThread(QThread):
    detections_signal = Signal(list) # List of dicts

    def __init__(self, model_path="yolov8n.pt", mock=False):
        super().__init__()
        self.model_path = model_path
        self.mock = mock
        self.running = True
        self.latest_frame = None
        self.roi = None # (x, y, w, h) relative to frame
        self.model = None

    def update_frame(self, frame, roi=None):
        self.latest_frame = frame
        self.roi = roi

    def run(self):
        print(f"Detector started. Mock={self.mock}, HasYOLO={HAS_YOLO}")
        if not self.mock and HAS_YOLO:
            try:
                self.model = YOLO(self.model_path)
            except Exception as e:
                print(f"Failed to load YOLO: {e}. Switching to Mock.")
                self.mock = True

        while self.running:
            if self.latest_frame is not None:
                frame = self.latest_frame
                
                # Crop to ROI if exists
                if self.roi:
                    rx, ry, rw, rh = self.roi
                    # Ensure ROI is valid
                    h, w = frame.shape[:2]
                    rx = max(0, rx); ry = max(0, ry)
                    rw = min(w - rx, rw); rh = min(h - ry, rh)
                    
                    if rw > 0 and rh > 0:
                        crop = frame[ry:ry+rh, rx:rx+rw]
                    else:
                        crop = frame
                        rx, ry = 0, 0
                else:
                    crop = frame
                    rx, ry = 0, 0

                results = []
                if self.mock or not HAS_YOLO:
                    # Mock Logic: Randomly detect a "Truck" moving
                    # Simulate a truck moving back and forth
                    t = time.time()
                    offset = int(np.sin(t) * 100) + 150
                    
                    # Only detect if crop is big enough
                    if crop.shape[0] > 50 and crop.shape[1] > 50:
                        results.append({
                            'label': 'truck',
                            'conf': 0.85 + (random.random() * 0.1),
                            'bbox': [offset + rx, 100 + ry, 100, 60] # x,y,w,h (Global coords)
                        })
                else:
                    # Real YOLO
                    # verbose=False to keep stdout clean
                    preds = self.model.predict(crop, verbose=False, classes=[2, 7]) # 2=car, 7=truck (COCO)
                    for r in preds:
                        for box in r.boxes:
                            b = box.xywh[0].cpu().numpy() # center_x, center_y, w, h (relative to CROP)
                            # Convert to top-left relative to crop
                            bx = b[0] - b[2]/2
                            by = b[1] - b[3]/2
                            
                            # Adjust to Global Frame
                            global_x = bx + rx
                            global_y = by + ry
                            
                            results.append({
                                'label': self.model.names[int(box.cls)],
                                'conf': float(box.conf),
                                'bbox': [global_x, global_y, float(b[2]), float(b[3])]
                            })

                self.detections_signal.emit(results)
                
                # Inference limit
                time.sleep(0.1) 
            else:
                time.sleep(0.01)

    def stop(self):
        self.running = False
        self.wait()
