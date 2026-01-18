import sys
from PySide6.QtWidgets import (QMainWindow, QVBoxLayout, QHBoxLayout, QWidget, 
                               QToolBar, QLabel, QApplication, QMessageBox,
                               QPushButton, QStatusBar, QFrame, QInputDialog)
from PySide6.QtGui import QAction, QIcon, QFont, QColor, QPalette
from PySide6.QtCore import Slot, Qt, QTimer

from ui.video_widget import VideoWidget
from core.video import VideoThread
from core.yolo_service import DetectionThread
from core.state_machine import StateMachine
from core.webhook import send_to_n8n

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🎯 Vision Console - H.I.T.L. System")
        self.resize(1280, 800)
        
        # Dark theme
        self.setStyleSheet("""
            QMainWindow { background-color: #1a1a2e; }
            QToolBar { background-color: #16213e; border: none; padding: 5px; }
            QToolBar QToolButton { 
                background-color: #0f3460; 
                color: #e94560; 
                border: 1px solid #e94560;
                border-radius: 5px;
                padding: 8px 15px;
                margin: 2px;
                font-weight: bold;
            }
            QToolBar QToolButton:hover { background-color: #e94560; color: white; }
            QStatusBar { background-color: #16213e; color: #00ff88; font-family: Consolas; }
            QLabel { color: #ffffff; }
            QPushButton { 
                background-color: #e94560; 
                color: white; 
                border: none; 
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #ff6b6b; }
        """)

        # Components
        self.video_thread = VideoThread()
        self.detector_thread = DetectionThread(mock=True)
        self.state_machine = StateMachine()
        self.first_run = True
        self.current_mode = "webcam"

        # UI Setup
        self.setup_ui()
        
        # Connections
        self.video_thread.frame_signal.connect(self.handle_frame)
        self.detector_thread.detections_signal.connect(self.handle_detections)
        self.video_widget.roi_changed.connect(self.update_roi)

        # Status Update Timer
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_status_bar)
        self.status_timer.start(1000)

        # Start Threads
        self.video_thread.start()
        self.detector_thread.start()
        
        # Show welcome message
        QTimer.singleShot(500, self.show_welcome)

    def setup_ui(self):
        # Central Widget
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Hint bar at top
        self.hint_bar = QLabel("💡 ПІДКАЗКА: Натисни і тягни мишку по відео, щоб створити зону спостереження (ROI)")
        self.hint_bar.setStyleSheet("""
            background-color: #0f3460; 
            color: #00ff88; 
            padding: 10px; 
            font-size: 14px;
            font-weight: bold;
        """)
        self.hint_bar.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.hint_bar)
        
        self.video_widget = VideoWidget()
        layout.addWidget(self.video_widget)

        # Toolbar
        toolbar = QToolBar("Controls")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        # Actions with tooltips
        ac_cam = QAction("📷 Веб-камера", self)
        ac_cam.setToolTip("Перемкнути на камеру ноутбука або USB-камеру")
        ac_cam.triggered.connect(self.switch_to_webcam)
        toolbar.addAction(ac_cam)

        ac_screen = QAction("🖥️ Екран", self)
        ac_screen.setToolTip("Захоплення екрану (YouTube, ігри, тощо)")
        ac_screen.triggered.connect(self.switch_to_screen)
        toolbar.addAction(ac_screen)

        ac_region = QAction("📐 Вибрати Зону Екрану", self)
        ac_region.setToolTip("Вибрати конкретну область екрану для захоплення")
        ac_region.triggered.connect(self.select_screen_region)
        toolbar.addAction(ac_region)

        ac_mock = QAction("🎭 Тест-режим", self)
        ac_mock.setToolTip("Увімкнути тестові дані без реальної камери")
        ac_mock.triggered.connect(self.switch_to_mock)
        toolbar.addAction(ac_mock)

        toolbar.addSeparator()
        
        ac_fs = QAction("⛶ На весь екран", self)
        ac_fs.setToolTip("Перемкнути повноекранний режим (F11)")
        ac_fs.triggered.connect(self.toggle_fullscreen)
        toolbar.addAction(ac_fs)
        
        ac_help = QAction("❓ Допомога", self)
        ac_help.setToolTip("Показати інструкцію")
        ac_help.triggered.connect(self.show_help)
        toolbar.addAction(ac_help)
        
        toolbar.addSeparator()
        
        ac_quit = QAction("✖ Вихід", self)
        ac_quit.setToolTip("Закрити програму")
        ac_quit.triggered.connect(self.close)
        toolbar.addAction(ac_quit)

        # Status Bar
        self.status_label = QLabel("⏳ СИСТЕМА ГОТОВА | Очікування кадрів...")
        self.statusBar().addWidget(self.status_label)

    def show_welcome(self):
        if self.first_run:
            self.first_run = False
            QMessageBox.information(self, "🎯 Vision Console", 
                """<h2>Вітаю у Vision Console!</h2>
                <p><b>Як користуватись:</b></p>
                <ol>
                    <li>📷 <b>"Веб-камера"</b> — реальна камера</li>
                    <li>🖥️ <b>"Екран"</b> — захоплення екрану (YouTube, ігри!)</li>
                    <li>📐 <b>"Вибрати Зону"</b> — вибрати частину екрану</li>
                    <li>🖱️ <b>Намалюй рамку</b> мишкою на відео (зона детекції)</li>
                </ol>
                <p><b>Кольори рамок:</b></p>
                <ul>
                    <li>🟡 Жовтий = TRACKING</li>
                    <li>🔴 Червоний = CONFIRMED</li>
                </ul>
                <p>Натисни <b>F11</b> для повноекранного режиму.</p>
                """)

    def show_help(self):
        QMessageBox.information(self, "❓ Допомога", 
            """<h2>Управління</h2>
            <table>
                <tr><td><b>📷 Веб-камера</b></td><td>Камера ноутбука/USB</td></tr>
                <tr><td><b>🖥️ Екран</b></td><td>Захоплення всього екрану</td></tr>
                <tr><td><b>📐 Вибрати Зону</b></td><td>Захоплення частини екрану</td></tr>
                <tr><td><b>Мишка (ЛКМ)</b></td><td>Намалювати зону детекції</td></tr>
                <tr><td><b>F11</b></td><td>Повноекранний режим</td></tr>
            </table>
            <h2>Для YouTube / Ігор</h2>
            <ol>
                <li>Натисни <b>🖥️ Екран</b></li>
                <li>Або <b>📐 Вибрати Зону</b> для конкретної області</li>
                <li>Введи координати (X, Y, Ширина, Висота)</li>
                <li>Намалюй рамку для детекції</li>
            </ol>
            """)

    def switch_to_webcam(self):
        self.current_mode = "webcam"
        self.video_thread.set_source(0)
        self.hint_bar.setText("📷 Режим: ВЕБА-КАМЕРА | Намалюй рамку мишкою для зони детекції")
        self.hint_bar.setStyleSheet("background-color: #0f3460; color: #00ff88; padding: 10px; font-size: 14px; font-weight: bold;")

    def switch_to_screen(self):
        self.current_mode = "screen"
        self.video_thread.set_screen_mode(None)  # Full screen
        self.hint_bar.setText("🖥️ Режим: ЕКРАН (повний) | Захоплення всього екрану!")
        self.hint_bar.setStyleSheet("background-color: #006666; color: #00ffff; padding: 10px; font-size: 14px; font-weight: bold;")

    def select_screen_region(self):
        # Dialog to input region
        text, ok = QInputDialog.getText(self, "📐 Вибір Зони Екрану", 
            "Введи координати (X, Y, Ширина, Висота):\nНаприклад: 100, 100, 800, 600")
        
        if ok and text:
            try:
                parts = [int(p.strip()) for p in text.split(",")]
                if len(parts) == 4:
                    x, y, w, h = parts
                    self.current_mode = "screen_region"
                    self.video_thread.set_screen_mode()
                    self.video_thread.set_screen_region(x, y, w, h)
                    self.hint_bar.setText(f"📐 Режим: ЗОНА ЕКРАНУ ({x}, {y}, {w}x{h}) | Захоплення вибраної області!")
                    self.hint_bar.setStyleSheet("background-color: #660066; color: #ff88ff; padding: 10px; font-size: 14px; font-weight: bold;")
                else:
                    QMessageBox.warning(self, "Помилка", "Потрібно 4 числа: X, Y, Ширина, Висота")
            except ValueError:
                QMessageBox.warning(self, "Помилка", "Некоректний формат. Використай: 100, 100, 800, 600")

    def switch_to_mock(self):
        self.current_mode = "mock"
        self.video_thread.set_source(0)
        self.detector_thread.mock = True
        self.hint_bar.setText("🎭 Режим: ТЕСТ | Симуляція без реальної камери")
        self.hint_bar.setStyleSheet("background-color: #3d0066; color: #ff88ff; padding: 10px; font-size: 14px; font-weight: bold;")

    @Slot(object)
    def handle_frame(self, frame):
        self.video_widget.update_frame(frame)
        roi = None
        if self.video_widget.roi_active:
            roi = self.video_widget.roi_rect.getRect()
        self.detector_thread.update_frame(frame, roi)

    @Slot(list)
    def handle_detections(self, detections):
        tracked_targets, events = self.state_machine.update(detections, 0.1)
        self.video_widget.update_detections(tracked_targets)
        
        for event in events:
            if event['type'] == 'confirmed':
                target = event['target']
                payload = {
                    "event": "target_confirmed",
                    "id": target.id,
                    "class": target.label,
                    "confidence": target.confidence,
                    "bbox": target.bbox
                }
                send_to_n8n(payload)
                self.hint_bar.setText(f"🔴 ЦІЛЬ ПІДТВЕРДЖЕНА: {target.label} (ID: {target.id})")
                self.hint_bar.setStyleSheet("background-color: #660000; color: #ff4444; padding: 10px; font-size: 14px; font-weight: bold;")

    @Slot(tuple)
    def update_roi(self, roi_tuple):
        if roi_tuple:
            self.hint_bar.setText(f"✅ Зона активна: {roi_tuple[2]}x{roi_tuple[3]} px | Детекція тільки всередині рамки")
            self.hint_bar.setStyleSheet("background-color: #006633; color: #00ff88; padding: 10px; font-size: 14px; font-weight: bold;")

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_F11:
            self.toggle_fullscreen()
        elif event.key() == Qt.Key_Escape and self.isFullScreen():
            self.showNormal()
        super().keyPressEvent(event)

    def update_status_bar(self):
        targets = len(self.state_machine.targets)
        confirmed = sum(1 for t in self.state_machine.targets.values() if t.status == "CONFIRMED")
        fps = 30
        
        if self.current_mode == "screen":
            mode = "🖥️ ЕКРАН"
        elif self.current_mode == "screen_region":
            mode = "📐 ЗОНА"
        elif self.current_mode == "mock":
            mode = "🎭 ТЕСТ"
        else:
            mode = "📷 КАМЕРА"
        
        roi_status = "✅ ON" if self.video_widget.roi_active else "⭕ OFF"
        self.status_label.setText(f"{mode} | FPS: {fps} | 🎯 Цілей: {targets} | 🔴 Підтверджено: {confirmed} | ROI: {roi_status}")

    def closeEvent(self, event):
        self.video_thread.stop()
        self.detector_thread.stop()
        event.accept()
