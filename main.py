#!/usr/bin/env python3
"""
Vision Console v3 - ЗВУК + Покращений Захват + YOLO
"""

import sys
import cv2
import numpy as np
import time
import os
from threading import Thread, Lock

# Libraries
import mss
import pygame
try:
    from ultralytics import YOLO
    HAS_YOLO = True
except ImportError:
    HAS_YOLO = False

# GUI
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QSlider, QSpinBox, QGroupBox, QCheckBox,
    QComboBox, QMessageBox, QLineEdit, QTextEdit
)
from PySide6.QtCore import Qt, QTimer, Signal, QObject
from PySide6.QtGui import QImage, QPixmap, QPainter, QPen, QColor, QFont, QIcon

from core.state_machine import StateMachine
from ui.themes import TERMINATOR_THEME, POKEMON_THEME, TELEGRAM_THEME, THEME_COLORS

class RegionSelector(QWidget):
    region_selected = Signal(int, int, int, int)
    
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setWindowOpacity(0.4)
        self.setCursor(Qt.CrossCursor)
        self.setStyleSheet("background-color: black;")
        
        self.start_pos = None
        self.current_pos = None
        self.is_dragging = False
        
        # Geometry: full screen
        screen = QApplication.primaryScreen().geometry()
        self.setGeometry(screen)
        
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.start_pos = event.globalPosition().toPoint()
            self.current_pos = self.start_pos
            self.is_dragging = True
            self.update()
            
    def mouseMoveEvent(self, event):
        if self.is_dragging:
            self.current_pos = event.globalPosition().toPoint()
            self.update()
            
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.is_dragging:
            self.is_dragging = False
            x1, y1 = self.start_pos.x(), self.start_pos.y()
            x2, y2 = self.current_pos.x(), self.current_pos.y()
            
            x = min(x1, x2)
            y = min(y1, y2)
            w = abs(x1 - x2)
            h = abs(y1 - y2)
            
            if w > 10 and h > 10:
                self.region_selected.emit(x, y, w, h)
            self.close()

    def paintEvent(self, event):
        if self.is_dragging and self.start_pos and self.current_pos:
            painter = QPainter(self)
            painter.setPen(QPen(QColor(0, 255, 0), 2))
            rect = QRect(self.start_pos, self.current_pos).normalized()
            painter.drawRect(rect)
            
            # Fill outside
            painter.setBrush(QColor(0, 0, 0, 100))
            full_rect = self.rect()
            painter.drawRect(0, 0, full_rect.width(), rect.top())
            painter.drawRect(0, rect.top(), rect.left(), rect.height())
            painter.drawRect(rect.right(), rect.top(), full_rect.width() - rect.right(), rect.height())
            painter.drawRect(0, rect.bottom(), full_rect.width(), full_rect.height() - rect.bottom())

class ScreenGrabber:
    def __init__(self):
        self.sct = mss.mss()
        self.region = None
        self.lock = Lock()
    
    def set_region(self, x, y, w, h):
        with self.lock:
            # MSS uses left, top, width, height
            self.region = {"left": int(x), "top": int(y), "width": int(w), "height": int(h)}
    
    def set_fullscreen(self):
        with self.lock:
            self.region = None
    
    def grab(self):
        with self.lock:
            if self.region:
                monitor = self.region
            else:
                monitor = self.sct.monitors[1]
        
        try:
            screenshot = self.sct.grab(monitor)
            # Convert to BGR for OpenCV
            frame = np.array(screenshot)
            frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
            return frame
        except Exception as e:
            print(f"Grab error: {e}")
            return None

class YOLODetector:
    def __init__(self, model_name="yolov8n.pt"):
        self.model = None
        self.model_name = model_name
        self.load_model()

    def load_model(self):
        if HAS_YOLO:
            try:
                self.model = YOLO(self.model_name)
            except Exception as e:
                print(f"YOLO load error: {e}")

    def detect(self, frame):
        if self.model is None:
            return []
        results = self.model.predict(frame, conf=0.35, verbose=False)
        detections = []
        for r in results:
            for box in r.boxes:
                b = box.xyxy[0].cpu().numpy()
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                label = self.model.names[cls]
                if label in ['tvmonitor', 'laptop', 'cell phone']:
                    continue
                detections.append({
                    'label': label,
                    'conf': conf,
                    'bbox': [int(b[0]), int(b[1]), int(b[2]-b[0]), int(b[3]-b[1])]
                })
        return detections

class VisionWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.frame = None
        self.detections = {} # Tracked targets {id: target}
        self.theme_name = "Terminator"
        self.setMinimumSize(640, 480)
        self.setStyleSheet("background-color: #000; border: 2px solid #333;")
    
    def update_frame(self, frame, detections, theme="Terminator"):
        self.frame = frame
        self.detections = detections
        self.theme_name = theme
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        if self.frame is None:
            painter.setPen(Qt.gray)
            painter.drawText(self.rect(), Qt.AlignCenter, "ОЧІКУВАННЯ ВІДЕО...")
            return

        h, w = self.frame.shape[:2]
        canvas_w = self.width()
        canvas_h = self.height()
        
        scale = min(canvas_w / w, canvas_h / h)
        nw, nh = int(w * scale), int(h * scale)
        ox = (canvas_w - nw) // 2
        oy = (canvas_h - nh) // 2

        # Draw frame
        rgb = cv2.cvtColor(self.frame, cv2.COLOR_BGR2RGB)
        rgb = cv2.resize(rgb, (nw, nh))
        qimg = QImage(rgb.data, nw, nh, nw * 3, QImage.Format_RGB888)
        painter.drawImage(ox, oy, qimg)

        # Draw detections (dict of TrackedTarget)
        colors = THEME_COLORS.get(self.theme_name, THEME_COLORS["Terminator"])
        
        if isinstance(self.detections, dict):
            for t_id, target in self.detections.items():
                x, y, bw, bh = target.bbox
                sx = int(x * scale) + ox
                sy = int(y * scale) + oy
                sw = int(bw * scale)
                sh = int(bh * scale)
                
                # Color based on status and theme
                if target.status == "CONFIRMED":
                    c = colors["bbox"]
                else:
                    c = colors["tracking"]
                
                color = QColor(*c)
                painter.setPen(QPen(color, 2))
                painter.drawRect(sx, sy, sw, sh)
                
                label = f"#{t_id} {target.label} {target.confidence:.0%}"
                painter.setFont(QFont("Consolas", 10, QFont.Bold))
                
                # Header box
                header_bg = QColor(*colors["text_bg"])
                header_fg = QColor(*colors["text_fg"])
                
                painter.setBrush(header_bg)
                painter.setPen(Qt.NoPen)
                rect = painter.fontMetrics().boundingRect(label)
                painter.drawRect(sx, sy - rect.height() - 4, rect.width() + 10, rect.height() + 4)
                
                painter.setPen(header_fg)
                painter.drawText(sx + 5, sy - 5, label)
        
        painter.end()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🎯 Vision Console v4 - THEMES")
        self.resize(1150, 800)
        self.current_theme = "Terminator"
        self.setup_audio()
        
        self.grabber = ScreenGrabber()
        self.detector = YOLODetector()
        self.state_machine = StateMachine()
        self.running = False
        self.last_detection_time = 0
        
        self.setup_ui()
        self.apply_theme("Terminator")
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.process_step)

    def setup_audio(self):
        try:
            pygame.mixer.init()
            self.sound_beep = pygame.mixer.Sound("/home/w/.gemini/antigravity/scratch/Desktop/vision_console/assets/beep.wav")
            self.sound_confirm = pygame.mixer.Sound("/home/w/.gemini/antigravity/scratch/Desktop/vision_console/assets/confirm.wav")
            print("Audio initialized.")
        except Exception as e:
            print(f"Audio error: {e}")
            self.sound_beep = None
            self.sound_confirm = None

    def setup_style(self):
        self.setStyleSheet("""
            QMainWindow { background-color: #0d1117; }
            QWidget { color: #c9d1d9; font-family: 'Segoe UI', sans-serif; }
            QGroupBox { border: 1px solid #30363d; border-radius: 8px; margin-top: 15px; padding-top: 10px; font-weight: bold; }
            QPushButton { 
                background-color: #238636; color: white; border: none; padding: 12px; border-radius: 6px; font-weight: bold; 
            }
            QPushButton:hover { background-color: #2ea043; }
            QPushButton#stop { background-color: #da3633; }
            QPushButton#stop:hover { background-color: #f85149; }
            QLineEdit, QSpinBox { 
                background-color: #161b22; border: 1px solid #30363d; padding: 5px; border-radius: 4px; color: #58a6ff; 
            }
        """)

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        
        # Left: Video
        self.video_widget = VisionWidget()
        main_layout.addWidget(self.video_widget, stretch=4)
        
        # Right: Controls
        sidebar = QWidget()
        sidebar.setFixedWidth(280)
        side_layout = QVBoxLayout(sidebar)
        
        self.lbl_title = QLabel("🎯 VISION CONTROL")
        self.lbl_title.setObjectName("title")
        side_layout.addWidget(self.lbl_title)
        
        # Power button
        self.btn_run = QPushButton("▶️ СТАРТ УВІМКНЕНО")
        self.btn_run.setCheckable(True)
        self.btn_run.clicked.connect(self.toggle_engine)
        side_layout.addWidget(self.btn_run)

        # UI Styles Selector
        style_grp = QGroupBox("🎨 СТИЛЬ UI")
        style_layout = QVBoxLayout(style_grp)
        self.combo_theme = QComboBox()
        self.combo_theme.addItems(["Terminator", "Pokémon", "Telegram"])
        self.combo_theme.currentTextChanged.connect(self.apply_theme)
        style_layout.addWidget(self.combo_theme)
        side_layout.addWidget(style_grp)
        
        # Screen Selection
        screen_grp = QGroupBox("🖥️ ВИБІР ЗОНИ")
        screen_layout = QVBoxLayout(screen_grp)
        
        self.btn_select = QPushButton("📐 Намалювати Рамку")
        self.btn_select.clicked.connect(self.start_region_selection)
        screen_layout.addWidget(self.btn_select)
        
        self.btn_full = QPushButton("🔲 Весь Екран")
        self.btn_full.clicked.connect(self.set_full)
        screen_layout.addWidget(self.btn_full)
        
        self.btn_yt = QPushButton("📺 YouTube (720p)")
        self.btn_yt.clicked.connect(lambda: self.set_region(100, 100, 1280, 720))
        screen_layout.addWidget(self.btn_yt)
        
        self.edit_region = QLineEdit("0, 0, 1920, 1080")
        screen_layout.addWidget(self.edit_region)
        
        side_layout.addWidget(screen_grp)
        
        # Sound control
        sound_grp = QGroupBox("🔊 ЗВУК")
        sound_layout = QVBoxLayout(sound_grp)
        self.chk_sound = QCheckBox("Сповіщення")
        self.chk_sound.setChecked(True)
        sound_layout.addWidget(self.chk_sound)
        side_layout.addWidget(sound_grp)
        
        # Statistics
        stats_grp = QGroupBox("📊 СТАТИСТИКА")
        stats_layout = QVBoxLayout(stats_grp)
        self.stats_label = QLabel("Цілей ще не виявлено")
        self.stats_label.setObjectName("stats")
        self.stats_label.setWordWrap(True)
        stats_layout.addWidget(self.stats_label)
        
        btn_reset_stats = QPushButton("🔄 Скинути")
        btn_reset_stats.clicked.connect(self.reset_stats)
        stats_layout.addWidget(btn_reset_stats)
        side_layout.addWidget(stats_grp)
        self.stats_data = {}
        
        # Monitoring Log
        log_grp = QGroupBox("📜 МОНІТОРИНГ")
        log_layout = QVBoxLayout(log_grp)
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setFixedHeight(120)
        log_layout.addWidget(self.log_area)
        side_layout.addWidget(log_grp)
        
        # Status
        self.status = QLabel("СТАТУС: ГОТОВИЙ")
        side_layout.addWidget(self.status)
        
        side_layout.addStretch()
        main_layout.addWidget(sidebar)

    def apply_theme(self, theme_name):
        self.current_theme = theme_name
        if theme_name == "Terminator":
            self.setStyleSheet(TERMINATOR_THEME)
        elif theme_name == "Pokémon":
            self.setStyleSheet(POKEMON_THEME)
        elif theme_name == "Telegram":
            self.setStyleSheet(TELEGRAM_THEME)
        self.log_event(f"🎨 Стиль змінено на: {theme_name}")

    def start_region_selection(self):
        self.selector = RegionSelector()
        self.selector.region_selected.connect(self.on_region_selected)
        self.selector.show()

    def on_region_selected(self, x, y, w, h):
        self.set_region(x, y, w, h)
        self.log_event(f"📐 Рамку встановлено: {w}x{h}")

    def reset_stats(self):
        self.stats_data = {}
        self.stats_label.setText("Цілей ще не виявлено")
        self.state_machine = StateMachine()
        self.log_event("🔄 Дані скинуті")
        self.play_sound(self.sound_beep)

    def log_event(self, message):
        timestamp = time.strftime("%H:%M:%S")
        self.log_area.append(f"[{timestamp}] {message}")
        self.log_area.verticalScrollBar().setValue(self.log_area.verticalScrollBar().maximum())

    def toggle_engine(self, checked):
        if checked:
            self.running = True
            self.btn_run.setText("⏹️ ЗУПИНИТИ")
            self.btn_run.setObjectName("stop")
            self.btn_run.setStyle(self.btn_run.style())
            self.timer.start(40)
            self.play_sound(self.sound_confirm)
            self.status.setText("СТАТУС: ЗАХОПЛЕННЯ...")
            self.log_event("🚀 Запуск")
        else:
            self.running = False
            self.btn_run.setText("▶️ СТАРТ УВІМКНЕНО")
            self.btn_run.setObjectName("")
            self.btn_run.setStyle(self.btn_run.style())
            self.timer.stop()
            self.status.setText("СТАТУС: ПАУЗА")
            self.log_event("🛑 Зупинка")

    def set_full(self):
        self.grabber.set_fullscreen()
        self.edit_region.setText("0, 0, 1920, 1080")
        self.play_sound(self.sound_beep)
        self.log_event("🖥️ Весь екран")

    def set_region(self, x, y, w, h):
        self.grabber.set_region(x, y, w, h)
        self.edit_region.setText(f"{x}, {y}, {w}, {h}")
        self.play_sound(self.sound_beep)

    def play_sound(self, sound):
        if self.chk_sound.isChecked() and sound:
            sound.play()

    def process_step(self):
        frame = self.grabber.grab()
        if frame is not None:
            detections = self.detector.detect(frame)
            
            # Update state machine
            tracked_targets, events = self.state_machine.update(detections, 0.04) # 0.04s approx 25fps
            
            self.video_widget.update_frame(frame, tracked_targets, self.current_theme)
            
            # Handle events from state machine
            for event in events:
                if event['type'] == 'confirmed':
                    target = event['target']
                    # Increment Statistics ONLY ONCE per unique target
                    self.stats_data[target.label] = self.stats_data.get(target.label, 0) + 1
                    
                    # Update stats display
                    stats_text = "\n".join([f"{k}: {v}" for k, v in self.stats_data.items()])
                    self.stats_label.setText(stats_text)
                    
                    # Log and beep
                    self.play_sound(self.sound_beep)
                    self.log_event(f"🎯 #{target.id} {target.label}")
        else:
            self.status.setText("СТАТУС: ПОМИЛКА!")
            self.log_event("⚠️ Помилка захоплення екрану!")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
