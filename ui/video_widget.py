from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, Signal, QRect, QPoint, QSize
from PySide6.QtGui import QImage, QPainter, QPen, QColor, QFont
import numpy as np

class VideoWidget(QWidget):
    roi_changed = Signal(tuple) # (x,y,w,h)

    def __init__(self):
        super().__init__()
        self.frame = None
        self.detections = {}  # Dict of {id: TrackedTarget}
        
        # ROI State
        self.roi_rect = QRect()
        self.roi_active = False
        self.roi_drag_start = None
        
        # Scaling
        self.scale_factor = 1.0
        self.offset_x = 0
        self.offset_y = 0
        
        self.setMouseTracking(True)
        self.setMinimumSize(640, 360)
        self.setStyleSheet("background-color: #111;")

    def update_frame(self, frame):
        self.frame = frame
        self.update()

    def update_detections(self, targets):
        # targets is a dict {id: TrackedTarget}
        self.detections = targets if targets else {}
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.Antialiasing)

            if self.frame is None:
                painter.setPen(Qt.white)
                painter.drawText(self.rect(), Qt.AlignCenter, "NO SIGNAL")
                return

            # 1. Draw Video
            w_widget = self.width()
            h_widget = self.height()
            h_img, w_img = self.frame.shape[:2]
            
            scale_w = w_widget / w_img
            scale_h = h_widget / h_img
            self.scale_factor = min(scale_w, scale_h)
            
            display_w = int(w_img * self.scale_factor)
            display_h = int(h_img * self.scale_factor)
            
            self.offset_x = (w_widget - display_w) // 2
            self.offset_y = (h_widget - display_h) // 2
            
            # Convert CV Frame to QImage
            rgb_frame = np.ascontiguousarray(self.frame[:, :, ::-1]) # BGR to RGB
            q_img = QImage(rgb_frame.data, w_img, h_img, w_img * 3, QImage.Format_RGB888)
            
            target_rect = QRect(self.offset_x, self.offset_y, display_w, display_h)
            painter.drawImage(target_rect, q_img)

            # 2. Draw ROI
            if self.roi_active and not self.roi_rect.isEmpty():
                v_roi = self.img_to_view_rect(self.roi_rect)
                
                pen = QPen(QColor(0, 255, 255, 200), 2, Qt.DashLine)
                painter.setPen(pen)
                painter.setBrush(Qt.NoBrush)
                painter.drawRect(v_roi)
                
                painter.setPen(Qt.cyan)
                painter.drawText(v_roi.topLeft() - QPoint(0, 5), "ACTIVE ZONE")

            # 3. Draw Detections
            if isinstance(self.detections, dict):
                for t_id, target in self.detections.items():
                    box = target.bbox
                    rect_img = QRect(int(box[0]), int(box[1]), int(box[2]), int(box[3]))
                    v_rect = self.img_to_view_rect(rect_img)
                    
                    # Color based on status
                    if target.status == "CONFIRMED":
                        color = QColor(255, 0, 0) # Red
                        thick = 3
                    elif target.status == "ACTION_REQUESTED":
                        color = QColor(0, 0, 255) # Blue
                        thick = 4
                    else: # TRACKING
                        color = QColor(255, 255, 0) # Yellow
                        thick = 2
                    
                    painter.setPen(QPen(color, thick))
                    painter.drawRect(v_rect)
                    
                    # Text Background
                    label = f"{target.label} {target.confidence:.2f} [{target.status}]"
                    painter.setFont(QFont("Consolas", 10, QFont.Bold))
                    fm = painter.fontMetrics()
                    txt_w = fm.horizontalAdvance(label) + 10
                    txt_h = fm.height() + 4
                    
                    bg_rect = QRect(v_rect.x(), v_rect.y() - txt_h, txt_w, txt_h)
                    painter.setBrush(color)
                    painter.setPen(Qt.NoPen)
                    painter.drawRect(bg_rect)
                    
                    painter.setPen(Qt.black)
                    painter.drawText(bg_rect, Qt.AlignCenter, label)
        finally:
            painter.end()

    # --- ROI Interaction ---
    def img_to_view_rect(self, rect):
        x = int(rect.x() * self.scale_factor) + self.offset_x
        y = int(rect.y() * self.scale_factor) + self.offset_y
        w = int(rect.width() * self.scale_factor)
        h = int(rect.height() * self.scale_factor)
        return QRect(x, y, w, h)

    def view_to_img_pt(self, pt):
        # pt can be QPointF or QPoint
        x = int((pt.x() - self.offset_x) / self.scale_factor) if self.scale_factor > 0 else 0
        y = int((pt.y() - self.offset_y) / self.scale_factor) if self.scale_factor > 0 else 0
        # Clamp
        if self.frame is not None:
            h, w = self.frame.shape[:2]
            x = max(0, min(x, w))
            y = max(0, min(y, h))
        return QPoint(x, y)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            img_pt = self.view_to_img_pt(event.position())
            self.roi_drag_start = img_pt
            self.roi_active = True
            self.roi_rect = QRect(img_pt.x(), img_pt.y(), 0, 0)
            self.update()

    def mouseMoveEvent(self, event):
        if self.roi_drag_start and event.buttons() & Qt.LeftButton:
            curr_pt = self.view_to_img_pt(event.position())
            
            x = min(self.roi_drag_start.x(), curr_pt.x())
            y = min(self.roi_drag_start.y(), curr_pt.y())
            w = abs(self.roi_drag_start.x() - curr_pt.x())
            h = abs(self.roi_drag_start.y() - curr_pt.y())
            
            self.roi_rect = QRect(x, y, w, h)
            self.update()

    def mouseReleaseEvent(self, event):
        if self.roi_drag_start:
            self.roi_drag_start = None
            x, y, w, h = self.roi_rect.getRect()
            if w > 10 and h > 10:
                self.roi_changed.emit((x, y, w, h))
            else:
                self.roi_active = False
                self.roi_changed.emit(None)
