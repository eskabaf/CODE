import sys
import random
import threading
import cv2
import numpy as np
import time
import queue
import base64
import math
from datetime import datetime
from flask import Flask, Response, render_template_string, jsonify
from PyQt6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton,
                             QLineEdit, QSpinBox, QVBoxLayout, QHBoxLayout,
                             QFormLayout, QGroupBox, QFileDialog, QMessageBox,
                             QDoubleSpinBox, QComboBox, QProgressBar, QGraphicsDropShadowEffect,
                             QTextEdit, QScrollArea)
from PyQt6.QtCore import QTimer, Qt, pyqtSignal, QObject, QRect, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import (QFont, QPainter, QColor, QPen, QPixmap, QImage,
                         QLinearGradient, QRadialGradient, QBrush, QFontDatabase)


# ==================== ВЕБ-СТРИМЕР (РОБОТЫ ВНИЗУ) ====================
class WebStreamer:
    def __init__(self):
        self.app = Flask(__name__)
        self.frame_queue = queue.Queue(maxsize=1)
        self.server_thread = None
        self.is_running = False

        # Данные для отображения
        self.left_team = "КОМАНДА 1"
        self.right_team = "КОМАНДА 2"
        self.left_robot = "РОБОТ 1"
        self.right_robot = "РОБОТ 2"
        self.timer = "03:00"
        self.left_team_logo = None
        self.right_team_logo = None
        self.left_robot_img = None
        self.right_robot_img = None

        # Дополнительные логотипы для правого верхнего угла
        self.top_logo1 = None
        self.top_logo2 = None

        # HTML шаблон с видео на весь экран и элементами поверх
        self.HTML_TEMPLATE = '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>KFU ROBOTS BATTLE • LIVE</title>
            <style>
                * { margin: 0; padding: 0; box-sizing: border-box; }
                body {
                    background: #000;
                    font-family: 'Courier New', monospace;
                    color: #E0F2E0;
                    height: 100vh;
                    overflow: hidden;
                }
                /* Видео на весь экран */
                .video-container {
                    position: fixed;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    background: #000;
                    z-index: 1;
                }
                .video-container img {
                    width: 100%;
                    height: 100%;
                    object-fit: cover;
                }
                /* Элементы поверх видео */
                .overlay {
                    position: fixed;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    pointer-events: none;
                    z-index: 2;
                }

                /* Верхняя панель с таймером и командами */
                .top-panel {
                    position: absolute;
                    top: 20px;
                    left: 50%;
                    transform: translateX(-50%);
                    display: flex;
                    align-items: center;
                    gap: 20px;
                    background: rgba(0, 0, 0, 0.6);
                    backdrop-filter: blur(5px);
                    border-radius: 50px;
                    padding: 10px 30px;
                    border: 2px solid #009349;
                    box-shadow: 0 0 20px rgba(0, 147, 73, 0.5);
                    pointer-events: auto;
                }

                /* Блок команды в верхней панели */
                .team-inline {
                    display: flex;
                    align-items: center;
                    gap: 10px;
                    min-width: 180px;
                }

                .team-inline.left {
                    justify-content: flex-end;
                }

                .team-inline.right {
                    justify-content: flex-start;
                }

                .team-inline .team-logo-small {
                    width: 40px;
                    height: 40px;
                    border-radius: 5px;
                    overflow: hidden;
                    border: 2px solid #009349;
                    background: #1D4731;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                }

                .team-inline .team-logo-small img {
                    width: 100%;
                    height: 100%;
                    object-fit: cover;
                }

                .team-inline .team-name-small {
                    font-size: 18px;
                    font-weight: bold;
                    color: #E0F2E0;
                    text-transform: uppercase;
                    text-shadow: 0 0 10px #009349;
                }

                /* Таймер */
                .timer-container {
                    text-align: center;
                    padding: 0 20px;
                }

                .timer {
                    font-size: 48px;
                    font-weight: bold;
                    color: #E0F2E0;
                    text-shadow: 0 0 10px #009349;
                    letter-spacing: 5px;
                    line-height: 1;
                }

                .timer-label {
                    font-size: 12px;
                    color: #E0F2E0;
                    opacity: 0.8;
                    letter-spacing: 2px;
                }

                /* Блоки роботов ВНИЗУ экрана */
                .robot-side {
                    position: absolute;
                    bottom: 120px;  /* РОБОТЫ ВНИЗУ */
                    display: flex;
                    align-items: center;
                    gap: 15px;
                    background: rgba(0, 0, 0, 0.5);
                    backdrop-filter: blur(5px);
                    border-radius: 50px;
                    padding: 10px 20px;
                    border: 2px solid #009349;
                    pointer-events: auto;
                }

                .robot-side.left {
                    left: 30px;
                }

                .robot-side.right {
                    right: 30px;
                }

                .robot-avatar {
                    width: 70px;
                    height: 70px;
                    border-radius: 50%;
                    overflow: hidden;
                    border: 3px solid #009349;
                    background: #1D4731;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                }

                .robot-avatar img {
                    width: 100%;
                    height: 100%;
                    object-fit: cover;
                }

                .robot-avatar span {
                    color: #E0F2E0;
                    font-size: 10px;
                    text-align: center;
                }

                .robot-name {
                    font-size: 24px;
                    font-weight: bold;
                    color: #E0F2E0;
                    text-transform: uppercase;
                    text-shadow: 0 0 10px #009349;
                }

                /* Блоки команд внизу по углам (над роботами) */
                .team-corner {
                    position: absolute;
                    bottom: 250px;  /* Подняли выше, чтобы освободить место для роботов */
                    display: flex;
                    align-items: center;
                    gap: 15px;
                    background: rgba(0, 0, 0, 0.5);
                    backdrop-filter: blur(5px);
                    border-radius: 50px;
                    padding: 10px 25px;
                    border: 2px solid #009349;
                    pointer-events: auto;
                }

                .team-corner.left {
                    left: 30px;
                }

                .team-corner.right {
                    right: 30px;
                }

                .team-logo {
                    width: 60px;
                    height: 60px;
                    border-radius: 10px;
                    overflow: hidden;
                    border: 2px solid #009349;
                    background: #1D4731;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                }

                .team-logo img {
                    width: 100%;
                    height: 100%;
                    object-fit: cover;
                }

                .team-name {
                    font-size: 24px;
                    font-weight: bold;
                    color: #E0F2E0;
                    text-transform: uppercase;
                    text-shadow: 0 0 10px #009349;
                }

                /* Логотипы в правом верхнем углу */
                .top-logos {
                    position: absolute;
                    top: 20px;
                    right: 20px;
                    display: flex;
                    gap: 15px;
                    z-index: 3;
                    pointer-events: auto;
                }

                .top-logo {
                    width: 60px;
                    height: 60px;
                    border-radius: 10px;
                    overflow: hidden;
                    border: 2px solid #009349;
                    background: #1D4731;
                    box-shadow: 0 0 15px rgba(0, 147, 73, 0.5);
                }

                .top-logo img {
                    width: 100%;
                    height: 100%;
                    object-fit: cover;
                }
            </style>
        </head>
        <body>
            <div class="video-container">
                <img src="/video_feed" alt="трансляция">
            </div>

            <div class="overlay">
                <!-- Верхняя панель с командами и таймером -->
                <div class="top-panel">
                    <!-- Левая команда -->
                    <div class="team-inline left">
                        <div class="team-name-small" id="left-team-name-top">{{ left_team }}</div>
                        <div class="team-logo-small" id="left-team-logo-top">
                            {% if left_team_logo %}
                            <img src="data:image/jpeg;base64,{{ left_team_logo }}" alt="logo">
                            {% else %}
                            <span>ЛОГО</span>
                            {% endif %}
                        </div>
                    </div>

                    <!-- Таймер -->
                    <div class="timer-container">
                        <div class="timer" id="timer">{{ timer }}</div>
                        <div class="timer-label">ВРЕМЯ БОЯ</div>
                    </div>

                    <!-- Правая команда -->
                    <div class="team-inline right">
                        <div class="team-logo-small" id="right-team-logo-top">
                            {% if right_team_logo %}
                            <img src="data:image/jpeg;base64,{{ right_team_logo }}" alt="logo">
                            {% else %}
                            <span>ЛОГО</span>
                            {% endif %}
                        </div>
                        <div class="team-name-small" id="right-team-name-top">{{ right_team }}</div>
                    </div>
                </div>

                <!-- Логотипы в правом верхнем углу -->
                <div class="top-logos">
                    <div class="top-logo" id="top-logo-1">
                        {% if top_logo1 %}
                        <img src="data:image/jpeg;base64,{{ top_logo1 }}" alt="logo1">
                        {% endif %}
                    </div>
                    <div class="top-logo" id="top-logo-2">
                        {% if top_logo2 %}
                        <img src="data:image/jpeg;base64,{{ top_logo2 }}" alt="logo2">
                        {% endif %}
                    </div>
                </div>

                <!-- Левый робот (ВНИЗУ) -->
                <div class="robot-side left">
                    <div class="robot-avatar" id="left-robot-avatar">
                        {% if left_robot_img %}
                        <img src="data:image/jpeg;base64,{{ left_robot_img }}" alt="robot">
                        {% else %}
                        <span>РОБОТ</span>
                        {% endif %}
                    </div>
                    <div class="robot-name" id="left-robot-name">{{ left_robot }}</div>
                </div>

                <!-- Правый робот (ВНИЗУ) -->
                <div class="robot-side right">
                    <div class="robot-name" id="right-robot-name">{{ right_robot }}</div>
                    <div class="robot-avatar" id="right-robot-avatar">
                        {% if right_robot_img %}
                        <img src="data:image/jpeg;base64,{{ right_robot_img }}" alt="robot">
                        {% else %}
                        <span>РОБОТ</span>
                        {% endif %}
                    </div>
                </div>
            </div>

            <script>
                function updateData() {
                    fetch('/api/status')
                        .then(r => r.json())
                        .then(d => {
                            // Обновляем таймер
                            document.getElementById('timer').innerText = d.timer;

                            // Обновляем имена роботов
                            document.getElementById('left-robot-name').innerText = d.left_robot;
                            document.getElementById('right-robot-name').innerText = d.right_robot;

                            // Обновляем имена команд везде
                            document.getElementById('left-team-name-top').innerText = d.left_team;
                            document.getElementById('right-team-name-top').innerText = d.right_team;
                            document.getElementById('left-team-name-bottom').innerText = d.left_team;
                            document.getElementById('right-team-name-bottom').innerText = d.right_team;
                        });
                }
                setInterval(updateData, 1000);
            </script>
        </body>
        </html>
        '''

        self.setup_routes()

    def setup_routes(self):
        @self.app.route('/')
        def index():
            # Кодируем изображения в base64
            left_team_logo_b64 = self._img_to_b64(self.left_team_logo)
            right_team_logo_b64 = self._img_to_b64(self.right_team_logo)
            left_robot_img_b64 = self._img_to_b64(self.left_robot_img)
            right_robot_img_b64 = self._img_to_b64(self.right_robot_img)
            top_logo1_b64 = self._img_to_b64(self.top_logo1)
            top_logo2_b64 = self._img_to_b64(self.top_logo2)

            return render_template_string(
                self.HTML_TEMPLATE,
                left_team=self.left_team,
                right_team=self.right_team,
                left_robot=self.left_robot,
                right_robot=self.right_robot,
                timer=self.timer,
                left_team_logo=left_team_logo_b64,
                right_team_logo=right_team_logo_b64,
                left_robot_img=left_robot_img_b64,
                right_robot_img=right_robot_img_b64,
                top_logo1=top_logo1_b64,
                top_logo2=top_logo2_b64
            )

        @self.app.route('/video_feed')
        def video_feed():
            return Response(self.generate_frames(),
                            mimetype='multipart/x-mixed-replace; boundary=frame')

        @self.app.route('/api/status')
        def api_status():
            return jsonify({
                'left_team': self.left_team,
                'right_team': self.right_team,
                'left_robot': self.left_robot,
                'right_robot': self.right_robot,
                'timer': self.timer
            })

    def _img_to_b64(self, img):
        if img is None:
            return None
        try:
            ret, buffer = cv2.imencode('.jpg', img)
            if ret:
                return base64.b64encode(buffer).decode()
        except:
            pass
        return None

    def generate_frames(self):
        while True:
            try:
                frame = self.frame_queue.get(timeout=1)
                if frame is not None:
                    ret, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                    if ret:
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' +
                               jpeg.tobytes() + b'\r\n')
            except queue.Empty:
                continue
            except Exception:
                continue

    def update_frame(self, frame):
        try:
            if self.frame_queue.full():
                self.frame_queue.get_nowait()
            self.frame_queue.put_nowait(frame)
        except:
            pass

    def update_info(self, left_team, right_team, left_robot, right_robot, timer):
        self.left_team = left_team
        self.right_team = right_team
        self.left_robot = left_robot
        self.right_robot = right_robot
        self.timer = timer

    def update_images(self, left_team_logo=None, right_team_logo=None,
                      left_robot_img=None, right_robot_img=None,
                      top_logo1=None, top_logo2=None):
        if left_team_logo is not None:
            self.left_team_logo = left_team_logo
        if right_team_logo is not None:
            self.right_team_logo = right_team_logo
        if left_robot_img is not None:
            self.left_robot_img = left_robot_img
        if right_robot_img is not None:
            self.right_robot_img = right_robot_img
        if top_logo1 is not None:
            self.top_logo1 = top_logo1
        if top_logo2 is not None:
            self.top_logo2 = top_logo2

    def start(self, port=5000, host='0.0.0.0'):
        if not self.is_running:
            self.is_running = True
            self.server_thread = threading.Thread(
                target=self.app.run,
                kwargs={'host': host, 'port': port, 'debug': False, 'threaded': True},
                daemon=True
            )
            self.server_thread.start()
            print(f"🌐 Веб-трансляция запущена: http://{host}:{port}")

    def stop(self):
        self.is_running = False


# ==================== РАБОТНИК КАМЕРЫ ====================
class CameraWorker(QObject):
    frame_ready = pyqtSignal(object)
    recording_stopped = pyqtSignal(str)
    recording_started = pyqtSignal()
    camera_switched = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.cap = None
        self.is_running = False
        self.is_recording = False
        self.out = None
        self.current_output_file = None
        self.fps = 30
        self.resolution = (640, 480)
        self.recordings_list = []
        self.current_device = 0
        self.available_devices = []
        self.web_streamer = None

    def set_web_streamer(self, web_streamer):
        self.web_streamer = web_streamer

    def scan_devices(self):
        self.available_devices = []
        for i in range(5):
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
            if cap.isOpened():
                self.available_devices.append(i)
                cap.release()
            else:
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    self.available_devices.append(i)
                    cap.release()
        return self.available_devices

    def switch_camera(self, device_index):
        if self.is_running:
            was_recording = self.is_recording
            if was_recording:
                self.stop_recording()

            self.is_running = False
            time.sleep(0.2)
            if self.cap:
                self.cap.release()

            self.current_device = device_index
            self.start_camera(self.current_device, self.resolution, self.fps)

            if was_recording:
                QTimer.singleShot(500, self.start_recording)

            self.camera_switched.emit(device_index)

    def start_camera(self, video_device=0, resolution=(640, 480), fps=30):
        try:
            self.resolution = resolution
            self.current_device = video_device
            self.fps = fps
            self.cap = cv2.VideoCapture(video_device, cv2.CAP_DSHOW)
            if not self.cap.isOpened():
                self.cap = cv2.VideoCapture(video_device)
                if not self.cap.isOpened():
                    raise Exception(f"Не удалось открыть камеру {video_device}")

            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, resolution[0])
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, resolution[1])
            self.cap.set(cv2.CAP_PROP_FPS, fps)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            self.resolution = (actual_width, actual_height)

            actual_fps = int(self.cap.get(cv2.CAP_PROP_FPS))
            if actual_fps > 0:
                self.fps = actual_fps

            self.is_running = True
            frame_time = 1.0 / self.fps
            last_time = time.time()

            while self.is_running:
                ret, frame = self.cap.read()
                if ret:
                    # Отправляем в веб-стример (BGR)
                    if self.web_streamer:
                        self.web_streamer.update_frame(frame)

                    # Если запись, сохраняем
                    if self.is_recording and self.out:
                        self.out.write(frame)

                    # Конвертируем в RGB для GUI
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    self.frame_ready.emit(frame_rgb)

                current_time = time.time()
                sleep_time = frame_time - (current_time - last_time)
                if sleep_time > 0:
                    time.sleep(sleep_time)
                last_time = current_time

        except Exception as e:
            print(f"Ошибка камеры {video_device}: {e}")
            self.is_running = False

    def start_recording(self):
        if not self.is_running or self.is_recording:
            return False
        try:
            self.current_output_file = f"battle_recording_{datetime.now().strftime('%Y%m%d_%H%M%S')}.avi"
            fourcc = cv2.VideoWriter_fourcc(*'XVID')
            self.out = cv2.VideoWriter(self.current_output_file, fourcc, self.fps, self.resolution)
            self.is_recording = True
            self.recording_started.emit()
            return True
        except Exception as e:
            print(f"Ошибка записи: {e}")
            return False

    def stop_recording(self):
        if self.is_recording and self.out:
            self.is_recording = False
            self.out.release()
            self.out = None
            if self.current_output_file:
                self.recordings_list.append(self.current_output_file)
                self.recording_stopped.emit(self.current_output_file)
                self.current_output_file = None

    def stop_camera(self):
        if self.is_recording:
            self.stop_recording()
        self.is_running = False
        time.sleep(0.1)
        if self.cap:
            self.cap.release()
        cv2.destroyAllWindows()

    def get_recordings_list(self):
        return self.recordings_list


# ==================== НЕОН-КНОПКА ====================
class NeonButton(QPushButton):
    def __init__(self, text, color="#009349", parent=None):
        super().__init__(text, parent)
        self.default_color = color
        self.hover_color = "#0F6035"
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(40)
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(15)
        shadow.setColor(QColor(color))
        shadow.setOffset(0, 0)
        self.setGraphicsEffect(shadow)


# ==================== АДМИНСКАЯ ПАНЕЛЬ ====================
class AdminPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KFU ROBOTS BATTLE // ADMIN PANEL")
        self.setGeometry(300, 200, 1100, 1000)

        # Переменные
        self.left_team_name = None
        self.right_team_name = None
        self.left_team_logo = None
        self.right_team_logo = None
        self.left_robot_name = None
        self.right_robot_name = None
        self.left_robot_image = None
        self.right_robot_image = None
        self.time_spinbox = None
        self.camera_index_spin = None
        self.fps_spinbox = None
        self.resolution_combo = None
        self.start_button = None
        self.fight_window = None
        self.particles = []
        self.institute_icon = None

        self.left_team_logo_path = None
        self.right_team_logo_path = None
        self.left_robot_path = None
        self.right_robot_path = None

        # Пути к дополнительным логотипам
        self.top_logo1_path = r"C:\Users\User\Desktop\logoairsi.jpg"
        self.top_logo2_path = r"C:\Users\User\Desktop\images.jpg"

        # Цветовая схема - изумрудная
        self.colors = {
            'primary': '#3CC864',
            'secondary': '#45D87A',
            'tertiary': '#2FB054',
            'light': '#7FE59C',
            'text': '#FFFFFF',
            'dark': '#1E6B35'
        }

        self.load_cyber_font()
        self.setup_ui()
        self.setup_animations()
        self.setup_particles()

        # Таймер для анимаций
        self.animation_timer = QTimer()
        self.animation_timer.timeout.connect(self.update_animations)
        self.animation_timer.start(50)

    def load_cyber_font(self):
        """Загрузка киберпанк шрифта"""
        try:
            font_id = QFontDatabase.addApplicationFont(":/fonts/cyber.ttf")
            if font_id != -1:
                font_family = QFontDatabase.applicationFontFamilies(font_id)[0]
                self.cyber_font = QFont(font_family)
            else:
                self.cyber_font = QFont("Courier New", 10, QFont.Weight.Bold)
        except:
            self.cyber_font = QFont("Courier New", 10, QFont.Weight.Bold)

    def setup_ui(self):
        # Фон - сплошной темный для контраста с изумрудными элементами
        self.setAutoFillBackground(True)
        palette = self.palette()
        palette.setColor(self.backgroundRole(), QColor(10, 20, 10))
        self.setPalette(palette)

        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(30, 30, 30, 30)

        # Заголовок с изумрудным цветом
        title_container = QWidget()
        title_layout = QVBoxLayout()

        title = QLabel(" KFU ROBOTS BATTLE ")
        title.setFont(QFont("Courier New", 32, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['primary']};
                background: transparent;
                padding: 20px;
                font-weight: bold;
            }}
        """)

        # Добавляем тень
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(30)
        shadow.setColor(QColor(self.colors['primary']))
        shadow.setOffset(0, 0)
        title.setGraphicsEffect(shadow)

        title_layout.addWidget(title)

        # Иконка института
        self.institute_icon = QLabel()
        self.institute_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.institute_icon.setFixedSize(300, 80)
        self.institute_icon.setStyleSheet(f"""
            QLabel {{
                border: 2px solid {self.colors['primary']};
                border-radius: 5px;
                background: {self.colors['dark']};
                padding: 5px;
                color: {self.colors['text']};
                font-weight: bold;
            }}
        """)

        self.institute_icon.setText("ИИРСИ // КФУ")
        self.institute_icon.setWordWrap(True)
        self.institute_icon.setFont(QFont("Courier New", 12, QFont.Weight.Bold))

        title_layout.addWidget(self.institute_icon)
        title_container.setLayout(title_layout)
        main_layout.addWidget(title_container)

        # Команды
        teams_group = self.create_cyber_groupbox(" КОМАНДЫ ")
        teams_layout = QHBoxLayout()
        teams_layout.setSpacing(20)

        # Левая команда
        left_team = self.create_team_widget("ЛЕВАЯ КОМАНДА", "left")
        left_team_layout = left_team.layout()

        left_logo_widget = QWidget()
        left_logo_layout = QHBoxLayout()
        self.left_team_logo = QLabel()
        self.left_team_logo.setFixedSize(80, 80)
        self.left_team_logo.setStyleSheet(f"""
            QLabel {{
                border: 2px solid {self.colors['primary']};
                background: {self.colors['dark']};
                border-radius: 5px;
                color: {self.colors['text']};
                font-weight: bold;
            }}
        """)
        self.left_team_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.left_team_logo.setText("ЛОГО")

        left_logo_btn = NeonButton("ЗАГРУЗИТЬ", self.colors['primary'])
        left_logo_btn.clicked.connect(lambda: self.load_image("left_team"))

        left_logo_layout.addWidget(self.left_team_logo)
        left_logo_layout.addWidget(left_logo_btn)
        left_logo_widget.setLayout(left_logo_layout)

        self.left_team_name = QLineEdit()
        self.left_team_name.setPlaceholderText("НАЗВАНИЕ КОМАНДЫ")
        self.left_team_name.setStyleSheet(self.get_lineedit_style())

        left_team_layout.addWidget(left_logo_widget)
        left_team_layout.addWidget(self.left_team_name)

        # Правая команда
        right_team = self.create_team_widget("ПРАВАЯ КОМАНДА", "right")
        right_team_layout = right_team.layout()

        right_logo_widget = QWidget()
        right_logo_layout = QHBoxLayout()
        self.right_team_logo = QLabel()
        self.right_team_logo.setFixedSize(80, 80)
        self.right_team_logo.setStyleSheet(f"""
            QLabel {{
                border: 2px solid {self.colors['primary']};
                background: {self.colors['dark']};
                border-radius: 5px;
                color: {self.colors['text']};
                font-weight: bold;
            }}
        """)
        self.right_team_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.right_team_logo.setText("ЛОГО")

        right_logo_btn = NeonButton("ЗАГРУЗИТЬ", self.colors['primary'])
        right_logo_btn.clicked.connect(lambda: self.load_image("right_team"))

        right_logo_layout.addWidget(self.right_team_logo)
        right_logo_layout.addWidget(right_logo_btn)
        right_logo_widget.setLayout(right_logo_layout)

        self.right_team_name = QLineEdit()
        self.right_team_name.setPlaceholderText("НАЗВАНИЕ КОМАНДЫ")
        self.right_team_name.setStyleSheet(self.get_lineedit_style())

        right_team_layout.addWidget(right_logo_widget)
        right_team_layout.addWidget(self.right_team_name)

        teams_layout.addWidget(left_team)
        teams_layout.addWidget(right_team)
        teams_group.setLayout(teams_layout)
        main_layout.addWidget(teams_group)

        # Роботы
        robots_group = self.create_cyber_groupbox(" РОБОТЫ ")
        robots_layout = QHBoxLayout()
        robots_layout.setSpacing(20)

        # Левый робот
        left_robot = self.create_team_widget("ЛЕВЫЙ РОБОТ", "left")
        left_robot_layout = left_robot.layout()

        left_robot_widget = QWidget()
        left_robot_img_layout = QHBoxLayout()
        self.left_robot_image = QLabel()
        self.left_robot_image.setFixedSize(80, 80)
        self.left_robot_image.setStyleSheet(f"""
            QLabel {{
                border: 2px solid {self.colors['primary']};
                background: {self.colors['dark']};
                border-radius: 5px;
                color: {self.colors['text']};
                font-weight: bold;
            }}
        """)
        self.left_robot_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.left_robot_image.setText("РОБОТ")

        left_robot_img_btn = NeonButton("ЗАГРУЗИТЬ", self.colors['primary'])
        left_robot_img_btn.clicked.connect(lambda: self.load_image("left_robot"))

        left_robot_img_layout.addWidget(self.left_robot_image)
        left_robot_img_layout.addWidget(left_robot_img_btn)
        left_robot_widget.setLayout(left_robot_img_layout)

        self.left_robot_name = QLineEdit()
        self.left_robot_name.setPlaceholderText("ИМЯ РОБОТА")
        self.left_robot_name.setStyleSheet(self.get_lineedit_style())

        left_robot_layout.addWidget(left_robot_widget)
        left_robot_layout.addWidget(self.left_robot_name)

        # Правый робот
        right_robot = self.create_team_widget("ПРАВЫЙ РОБОТ", "right")
        right_robot_layout = right_robot.layout()

        right_robot_widget = QWidget()
        right_robot_img_layout = QHBoxLayout()
        self.right_robot_image = QLabel()
        self.right_robot_image.setFixedSize(80, 80)
        self.right_robot_image.setStyleSheet(f"""
            QLabel {{
                border: 2px solid {self.colors['primary']};
                background: {self.colors['dark']};
                border-radius: 5px;
                color: {self.colors['text']};
                font-weight: bold;
            }}
        """)
        self.right_robot_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.right_robot_image.setText("РОБОТ")

        right_robot_img_btn = NeonButton("ЗАГРУЗИТЬ", self.colors['primary'])
        right_robot_img_btn.clicked.connect(lambda: self.load_image("right_robot"))

        right_robot_img_layout.addWidget(self.right_robot_image)
        right_robot_img_layout.addWidget(right_robot_img_btn)
        right_robot_widget.setLayout(right_robot_img_layout)

        self.right_robot_name = QLineEdit()
        self.right_robot_name.setPlaceholderText("ИМЯ РОБОТА")
        self.right_robot_name.setStyleSheet(self.get_lineedit_style())

        right_robot_layout.addWidget(right_robot_widget)
        right_robot_layout.addWidget(self.right_robot_name)

        robots_layout.addWidget(left_robot)
        robots_layout.addWidget(right_robot)
        robots_group.setLayout(robots_layout)
        main_layout.addWidget(robots_group)

        # Настройки
        settings_group = self.create_cyber_groupbox(" НАСТРОЙКИ БОЯ ")
        settings_layout = QFormLayout()
        settings_layout.setSpacing(15)

        # Время боя
        time_widget = QWidget()
        time_layout = QHBoxLayout()
        time_layout.setContentsMargins(0, 0, 0, 0)

        self.time_spinbox = QSpinBox()
        self.time_spinbox.setRange(1, 60)
        self.time_spinbox.setValue(3)
        self.time_spinbox.setStyleSheet(self.get_spinbox_style())

        self.time_progress = QProgressBar()
        self.time_progress.setRange(1, 60)
        self.time_progress.setValue(3)
        self.time_progress.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid {self.colors['primary']};
                border-radius: 3px;
                text-align: center;
                color: {self.colors['text']};
                background: {self.colors['dark']};
            }}
            QProgressBar::chunk {{
                background: {self.colors['primary']};
                border-radius: 3px;
            }}
        """)

        self.time_spinbox.valueChanged.connect(self.time_progress.setValue)

        time_layout.addWidget(self.time_spinbox)
        time_layout.addWidget(QLabel("МИН"))
        time_layout.addWidget(self.time_progress)
        time_widget.setLayout(time_layout)
        settings_layout.addRow(" ВРЕМЯ БОЯ:", time_widget)

        # Камера и FPS
        camera_widget = QWidget()
        camera_layout = QHBoxLayout()
        camera_layout.setContentsMargins(0, 0, 0, 0)

        self.camera_index_spin = QSpinBox()
        self.camera_index_spin.setRange(0, 10)
        self.camera_index_spin.setValue(0)
        self.camera_index_spin.setStyleSheet(self.get_spinbox_style())

        self.resolution_combo = QComboBox()
        self.resolution_combo.addItems(["640x480", "1280x720", "1920x1080"])
        self.resolution_combo.setCurrentIndex(1)
        self.resolution_combo.setStyleSheet(f"""
            QComboBox {{
                background-color: {self.colors['secondary']};
                border: 1px solid {self.colors['primary']};
                border-radius: 3px;
                padding: 5px;
                color: {self.colors['text']};
                font-weight: bold;
            }}
            QComboBox::drop-down {{
                border: none;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid {self.colors['primary']};
                margin-right: 5px;
            }}
        """)

        self.fps_spinbox = QSpinBox()
        self.fps_spinbox.setRange(15, 60)
        self.fps_spinbox.setValue(30)
        self.fps_spinbox.setSuffix(" FPS")
        self.fps_spinbox.setStyleSheet(self.get_spinbox_style())

        camera_layout.addWidget(self.camera_index_spin)
        camera_layout.addWidget(self.resolution_combo)
        camera_layout.addWidget(self.fps_spinbox)
        camera_widget.setLayout(camera_layout)
        settings_layout.addRow(" КАМЕРА/FPS:", camera_widget)

        # Полноэкранный режим
        self.fullscreen_check = QPushButton("ПОЛНЫЙ ЭКРАН")
        self.fullscreen_check.setCheckable(True)
        self.fullscreen_check.setChecked(True)
        self.fullscreen_check.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['secondary']};
                border: 1px solid {self.colors['primary']};
                border-radius: 3px;
                padding: 8px;
                color: {self.colors['text']};
                font-weight: bold;
            }}
            QPushButton:checked {{
                background-color: {self.colors['primary']};
                color: #FFFFFF;
            }}
        """)
        settings_layout.addRow(" РЕЖИМ:", self.fullscreen_check)

        settings_group.setLayout(settings_layout)
        main_layout.addWidget(settings_group)

        # Панель горячих клавиш
        hotkeys_group = self.create_cyber_groupbox(" ГОРЯЧИЕ КЛАВИШИ")
        hotkeys_layout = QVBoxLayout()

        hotkeys_text = QTextEdit()
        hotkeys_text.setReadOnly(True)
        hotkeys_text.setMaximumHeight(150)
        hotkeys_text.setStyleSheet(f"""
            QTextEdit {{
                background-color: {self.colors['dark']};
                border: 1px solid {self.colors['primary']};
                border-radius: 3px;
                color: {self.colors['text']};
                font-family: 'Courier New';
                font-size: 11px;
                padding: 10px;
                font-weight: bold;
            }}
        """)

        hotkeys_info = """
╔══════════════════════════════════════════════════════════╗
║                    ГОРЯЧИЕ КЛАВИШИ                       ║
╠══════════════════════════════════════════════════════════╣
║  Ctrl + R    →  Начать запись видео                      ║
║  Ctrl + S    →  Остановить запись видео                  ║
║  Ctrl + C    →  Переключение между камерами              ║
║  ESC         →  Выход из режима боя (возврат в админку)  ║
╚══════════════════════════════════════════════════════════╝
        """

        hotkeys_text.setText(hotkeys_info)
        hotkeys_layout.addWidget(hotkeys_text)
        hotkeys_group.setLayout(hotkeys_layout)
        main_layout.addWidget(hotkeys_group)

        # Кнопки управления
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(20)

        self.start_button = QPushButton(" НАЧАТЬ БОЙ ")
        self.start_button.setFont(QFont("Courier New", 16, QFont.Weight.Bold))
        self.start_button.setFixedHeight(60)
        self.start_button.setStyleSheet(f"""
            QPushButton {{
                background: {self.colors['primary']};
                border: none;
                border-radius: 5px;
                color: white;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background: {self.colors['secondary']};
            }}
        """)

        # Тень для кнопки старта
        start_shadow = QGraphicsDropShadowEffect()
        start_shadow.setBlurRadius(30)
        start_shadow.setColor(QColor(self.colors['primary']))
        start_shadow.setOffset(0, 0)
        self.start_button.setGraphicsEffect(start_shadow)

        self.start_button.clicked.connect(self.start_fight)
        buttons_layout.addWidget(self.start_button)

        cancel_button = QPushButton("✕ ОТМЕНА")
        cancel_button.setFont(QFont("Courier New", 14))
        cancel_button.setFixedHeight(60)
        cancel_button.setStyleSheet(f"""
            QPushButton {{
                background: {self.colors['primary']};
                border: none;
                border-radius: 5px;
                color: white;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background: {self.colors['secondary']};
            }}
        """)
        cancel_button.clicked.connect(self.close)
        buttons_layout.addWidget(cancel_button)

        main_layout.addStretch()
        main_layout.addLayout(buttons_layout)

        self.setLayout(main_layout)

    def create_cyber_groupbox(self, title):
        """Создание стилизованного GroupBox с изумрудными цветами"""
        group = QGroupBox(title)
        group.setFont(QFont("Courier New", 12, QFont.Weight.Bold))
        group.setStyleSheet(f"""
            QGroupBox {{
                border: 2px solid {self.colors['primary']};
                border-radius: 5px;
                margin-top: 15px;
                color: {self.colors['primary']};
                font-weight: bold;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 10px;
                background-color: {self.colors['dark']};
                border-radius: 3px;
            }}
        """)
        return group

    def create_team_widget(self, title, side):
        """Создание виджета команды"""
        widget = QWidget()
        layout = QVBoxLayout()

        label = QLabel(title)
        label.setFont(QFont("Courier New", 10, QFont.Weight.Bold))
        label.setStyleSheet(f"color: {self.colors['primary']};")
        layout.addWidget(label)

        widget.setLayout(layout)
        return widget

    def get_lineedit_style(self):
        return f"""
            QLineEdit {{
                background-color: {self.colors['dark']};
                border: 2px solid {self.colors['primary']};
                border-radius: 3px;
                padding: 8px;
                color: {self.colors['text']};
                font-family: 'Courier New';
                font-weight: bold;
            }}
            QLineEdit:focus {{
                border-color: {self.colors['light']};
            }}
        """

    def get_spinbox_style(self):
        return f"""
            QSpinBox {{
                background-color: {self.colors['dark']};
                border: 2px solid {self.colors['primary']};
                border-radius: 3px;
                padding: 5px;
                color: {self.colors['text']};
                font-weight: bold;
            }}
            QSpinBox::up-button, QSpinBox::down-button {{
                border: none;
                background-color: {self.colors['secondary']};
                border-radius: 2px;
            }}
        """

    def setup_animations(self):
        """Настройка анимаций"""
        self.animations = []

    def setup_particles(self):
        """Создание частиц для фона изумрудных цветов"""
        self.particles = []
        for _ in range(40):
            particle = {
                'x': random.randint(0, self.width()),
                'y': random.randint(0, self.height()),
                'size': random.randint(1, 3),
                'speed': random.uniform(0.3, 1.5),
                'color': random.choice([self.colors['primary'],
                                        self.colors['secondary'],
                                        self.colors['light']]),
                'alpha': random.randint(30, 80)
            }
            self.particles.append(particle)

    def update_animations(self):
        """Обновление анимаций"""
        for particle in self.particles:
            particle['y'] += particle['speed']
            if particle['y'] > self.height():
                particle['y'] = 0
                particle['x'] = random.randint(0, self.width())
        self.update()

    def paintEvent(self, event):
        """Отрисовка фона с частицами"""
        super().paintEvent(event)

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Рисуем частицы
        for particle in self.particles:
            color = QColor(particle['color'])
            color.setAlpha(particle['alpha'])
            painter.setPen(color)
            painter.setBrush(color)
            painter.drawEllipse(int(particle['x']), int(particle['y']),
                                particle['size'], particle['size'])

        # Рисуем сетку
        painter.setPen(QPen(QColor(self.colors['primary']), 1, Qt.PenStyle.DotLine))
        for i in range(0, self.width(), 60):
            painter.drawLine(i, 0, i, self.height())
        for i in range(0, self.height(), 60):
            painter.drawLine(0, i, self.width(), i)

    def load_image(self, target):
        """Загрузка изображения"""
        file_path, _ = QFileDialog.getOpenFileName(self, "Выберите изображение", "",
                                                   "Images (*.png *.jpg *.jpeg *.bmp)")
        if file_path:
            pixmap = QPixmap(file_path)
            if not pixmap.isNull():
                pixmap = pixmap.scaled(70, 70, Qt.AspectRatioMode.KeepAspectRatio,
                                       Qt.TransformationMode.SmoothTransformation)

                if target == "left_team":
                    self.left_team_logo.setPixmap(pixmap)
                    self.left_team_logo.setText("")
                    self.left_team_logo_path = file_path
                elif target == "right_team":
                    self.right_team_logo.setPixmap(pixmap)
                    self.right_team_logo.setText("")
                    self.right_team_logo_path = file_path
                elif target == "left_robot":
                    self.left_robot_image.setPixmap(pixmap)
                    self.left_robot_image.setText("")
                    self.left_robot_path = file_path
                elif target == "right_robot":
                    self.right_robot_image.setPixmap(pixmap)
                    self.right_robot_image.setText("")
                    self.right_robot_path = file_path

    def start_fight(self):
        """Начало боя"""
        try:
            resolution = tuple(map(int, self.resolution_combo.currentText().split('x')))
            camera_settings = {
                'video_device': self.camera_index_spin.value(),
                'resolution': resolution,
                'fps': self.fps_spinbox.value()
            }

            self.fight_window = CyberFightWindow(
                left_team_name=self.left_team_name.text() or "TEAM LEFT",
                right_team_name=self.right_team_name.text() or "TEAM RIGHT",
                left_robot_name=self.left_robot_name.text() or "ROBOT 1",
                right_robot_name=self.right_robot_name.text() or "ROBOT 2",
                fight_time=self.time_spinbox.value() * 60,
                fullscreen=self.fullscreen_check.isChecked(),
                left_team_logo=self.left_team_logo_path,
                right_team_logo=self.right_team_logo_path,
                left_robot_image=self.left_robot_path,
                right_robot_image=self.right_robot_path,
                camera_settings=camera_settings,
                admin_panel=self,
                top_logo1_path=self.top_logo1_path,
                top_logo2_path=self.top_logo2_path
            )
            self.fight_window.show()
            self.hide()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось начать бой: {e}")


# ==================== ОКНО БОЯ (С ВЕБ-ТРАНСЛЯЦИЕЙ) ====================
class CyberFightWindow(QWidget):
    def __init__(self, left_team_name, right_team_name, left_robot_name, right_robot_name,
                 fight_time, fullscreen=True, left_team_logo=None, right_team_logo=None,
                 left_robot_image=None, right_robot_image=None, camera_settings=None, admin_panel=None,
                 top_logo1_path=None, top_logo2_path=None):
        super().__init__()

        self.left_team_name = left_team_name.upper()
        self.right_team_name = right_team_name.upper()
        self.left_robot_name = left_robot_name.upper()
        self.right_robot_name = right_robot_name.upper()
        self.left_team_logo_path = left_team_logo
        self.right_team_logo_path = right_team_logo
        self.left_robot_path = left_robot_image
        self.right_robot_path = right_robot_image
        self.top_logo1_path = top_logo1_path
        self.top_logo2_path = top_logo2_path
        self.fullscreen = fullscreen
        self.camera_settings = camera_settings or {}
        self.admin_panel = admin_panel
        self.current_camera = camera_settings.get('video_device', 0)

        self.colors = {
            'primary': '#009349',
            'secondary': '#0F6035',
            'tertiary': '#1D4731',
            'light': '#2A8C4A',
            'text': '#E0F2E0'
        }

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setGeometry(100, 100, 1400, 900)

        self.max_time = fight_time
        self.remaining_time = self.max_time
        self.is_paused = False
        self.is_finished = False

        self.particles = []
        self.energy_waves = []

        self.camera_worker = None
        self.camera_thread = None
        self.web_streamer = None

        # Переменные для изображений OpenCV
        self.left_team_logo_cv = None
        self.right_team_logo_cv = None
        self.left_robot_img_cv = None
        self.right_robot_img_cv = None
        self.top_logo1_cv = None
        self.top_logo2_cv = None

        self.setup_ui()
        self.load_images()
        self.setup_camera()
        self.setup_effects()

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_timer)
        self.timer.start(1000)

        self.web_info_timer = QTimer()
        self.web_info_timer.timeout.connect(self.update_web_info)
        self.web_info_timer.start(1000)

        self.effects_timer = QTimer()
        self.effects_timer.timeout.connect(self.update_effects)
        self.effects_timer.start(50)

        if self.fullscreen:
            self.showFullScreen()

    def setup_ui(self):
        self.setStyleSheet(f"""
            QWidget {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 {self.colors['tertiary']},
                    stop:0.5 {self.colors['secondary']},
                    stop:1 {self.colors['primary']});
            }}
        """)

        self.camera_label = QLabel(self)
        self.camera_label.setGeometry(0, 0, self.width(), self.height())
        self.camera_label.setStyleSheet("background-color: #000;")
        self.camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.create_hud()
        self.create_robot_panels()

        self.timeout_label = QLabel("⚡ TIME OUT ⚡", self)
        self.timeout_label.setGeometry(self.width() // 2 - 300, self.height() // 2 - 60, 600, 120)
        self.timeout_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.timeout_label.setFont(QFont("Courier New", 72, QFont.Weight.Bold))
        self.timeout_label.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text']};
                background-color: {self.colors['secondary']};
                border: 3px solid {self.colors['primary']};
                border-radius: 10px;
                padding: 20px;
                font-weight: bold;
            }}
        """)
        self.timeout_label.hide()

        self.winner_label = QLabel(self)
        self.winner_label.setGeometry(self.width() // 2 - 300, self.height() // 2 - 60, 600, 120)
        self.winner_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.winner_label.setFont(QFont("Courier New", 48, QFont.Weight.Bold))
        self.winner_label.hide()

    def create_hud(self):
        self.hud_panel = QWidget(self)
        self.hud_panel.setGeometry(self.width() // 2 - 600, 20, 1200, 120)
        self.hud_panel.setStyleSheet(f"""
            QWidget {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(0, 147, 73, 180),
                    stop:0.5 rgba(15, 96, 53, 180),
                    stop:1 rgba(0, 147, 73, 180));
                border: 2px solid {self.colors['primary']};
                border-radius: 10px;
            }}
        """)

        # Левая команда
        left_widget = QWidget(self.hud_panel)
        left_widget.setGeometry(10, 10, 250, 100)
        self.left_team_logo_label = QLabel(left_widget)
        self.left_team_logo_label.setGeometry(10, 10, 60, 60)
        self.left_team_logo_label.setStyleSheet(f"""
            QLabel {{
                border: 2px solid {self.colors['primary']};
                background: rgba(0, 147, 73, 0.3);
                border-radius: 5px;
                color: {self.colors['text']};
            }}
        """)
        self.left_team_logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.left_team_logo_label.setText("ЛОГО")
        left_name = QLabel(self.left_team_name, left_widget)
        left_name.setGeometry(80, 10, 160, 60)
        left_name.setFont(QFont("Courier New", 14, QFont.Weight.Bold))
        left_name.setStyleSheet(f"color: {self.colors['text']}; background: transparent;")
        left_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left_name.setWordWrap(True)

        # Таймер
        timer_widget = QWidget(self.hud_panel)
        timer_widget.setGeometry(470, 10, 260, 100)
        self.timer_label = QLabel(timer_widget)
        self.timer_label.setGeometry(0, 0, 260, 60)
        self.timer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.timer_label.setFont(QFont("Courier New", 48, QFont.Weight.Bold))
        self.timer_label.setStyleSheet(f"color: {self.colors['text']}; background: transparent;")
        self.timer_progress = QProgressBar(timer_widget)
        self.timer_progress.setGeometry(30, 70, 200, 10)
        self.timer_progress.setRange(0, self.max_time)
        self.timer_progress.setValue(self.max_time)
        self.timer_progress.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid {self.colors['primary']};
                border-radius: 5px;
                background: {self.colors['tertiary']};
            }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {self.colors['primary']}, 
                    stop:1 {self.colors['light']});
                border-radius: 5px;
            }}
        """)

        # Правая команда
        right_widget = QWidget(self.hud_panel)
        right_widget.setGeometry(940, 10, 250, 100)
        self.right_team_logo_label = QLabel(right_widget)
        self.right_team_logo_label.setGeometry(180, 10, 60, 60)
        self.right_team_logo_label.setStyleSheet(f"""
            QLabel {{
                border: 2px solid {self.colors['primary']};
                background: rgba(0, 147, 73, 0.3);
                border-radius: 5px;
                color: {self.colors['text']};
            }}
        """)
        self.right_team_logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.right_team_logo_label.setText("ЛОГО")
        right_name = QLabel(self.right_team_name, right_widget)
        right_name.setGeometry(10, 10, 160, 60)
        right_name.setFont(QFont("Courier New", 14, QFont.Weight.Bold))
        right_name.setStyleSheet(f"color: {self.colors['text']}; background: transparent;")
        right_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_name.setWordWrap(True)

        self.update_timer_label()

    def create_robot_panels(self):
        # Левый робот
        left_robot_container = QWidget(self)
        left_robot_container.setGeometry(50, self.height() - 350, 250, 300)
        left_robot_container.setStyleSheet(f"""
            QWidget {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(0, 147, 73, 180),
                    stop:1 rgba(15, 96, 53, 180));
                border: 2px solid {self.colors['primary']};
                border-radius: 10px;
            }}
        """)
        self.left_robot_label = QLabel(left_robot_container)
        self.left_robot_label.setGeometry(25, 25, 200, 200)
        self.left_robot_label.setStyleSheet(f"""
            QLabel {{
                border: 2px solid {self.colors['primary']};
                background: rgba(0, 0, 0, 0.5);
                border-radius: 5px;
                color: {self.colors['text']};
            }}
        """)
        self.left_robot_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.left_robot_label.setText("РОБОТ")
        left_name = QLabel(self.left_robot_name, left_robot_container)
        left_name.setGeometry(25, 190, 200, 30)
        left_name.setFont(QFont("Courier New", 10, QFont.Weight.Bold))
        left_name.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text']};
                border: 1px solid {self.colors['primary']};
                border-radius: 3px;
                background: rgba(0, 147, 73, 0.3);
                padding: 5px;
            }}
        """)
        left_name.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Правый робот
        right_robot_container = QWidget(self)
        right_robot_container.setGeometry(self.width() - 300, self.height() - 350, 250, 300)
        right_robot_container.setStyleSheet(f"""
            QWidget {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(15, 96, 53, 180),
                    stop:1 rgba(0, 147, 73, 180));
                border: 2px solid {self.colors['primary']};
                border-radius: 10px;
            }}
        """)
        self.right_robot_label = QLabel(right_robot_container)
        self.right_robot_label.setGeometry(25, 25, 200, 200)
        self.right_robot_label.setStyleSheet(f"""
            QLabel {{
                border: 2px solid {self.colors['primary']};
                background: rgba(0, 0, 0, 0.5);
                border-radius: 5px;
                color: {self.colors['text']};
            }}
        """)
        self.right_robot_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.right_robot_label.setText("РОБОТ")
        right_name = QLabel(self.right_robot_name, right_robot_container)
        right_name.setGeometry(25, 190, 200, 30)
        right_name.setFont(QFont("Courier New", 10, QFont.Weight.Bold))
        right_name.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text']};
                border: 1px solid {self.colors['primary']};
                border-radius: 3px;
                background: rgba(0, 147, 73, 0.3);
                padding: 5px;
            }}
        """)
        right_name.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def setup_effects(self):
        for _ in range(30):
            particle = {
                'x': random.randint(0, self.width()),
                'y': random.randint(0, self.height()),
                'size': random.randint(1, 3),
                'speed': random.uniform(0.3, 1.5),
                'color': random.choice([self.colors['primary'],
                                        self.colors['light'],
                                        self.colors['secondary']]),
                'alpha': random.randint(20, 50)
            }
            self.particles.append(particle)

    def update_effects(self):
        for particle in self.particles:
            particle['y'] += particle['speed']
            if particle['y'] > self.height():
                particle['y'] = 0
                particle['x'] = random.randint(0, self.width())
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for particle in self.particles:
            color = QColor(particle['color'])
            color.setAlpha(particle['alpha'])
            painter.setPen(color)
            painter.setBrush(color)
            painter.drawEllipse(int(particle['x']), int(particle['y']),
                                particle['size'], particle['size'])

    def load_images(self):
        # Загрузка логотипов команд и фото роботов для отображения в окне боя
        if self.left_team_logo_path:
            pixmap = QPixmap(self.left_team_logo_path)
            if not pixmap.isNull():
                pixmap = pixmap.scaled(50, 50, Qt.AspectRatioMode.KeepAspectRatio,
                                       Qt.TransformationMode.SmoothTransformation)
                self.left_team_logo_label.setPixmap(pixmap)
                self.left_team_logo_label.setText("")
        if self.right_team_logo_path:
            pixmap = QPixmap(self.right_team_logo_path)
            if not pixmap.isNull():
                pixmap = pixmap.scaled(50, 50, Qt.AspectRatioMode.KeepAspectRatio,
                                       Qt.TransformationMode.SmoothTransformation)
                self.right_team_logo_label.setPixmap(pixmap)
                self.right_team_logo_label.setText("")
        if self.left_robot_path:
            pixmap = QPixmap(self.left_robot_path)
            if not pixmap.isNull():
                pixmap = pixmap.scaled(180, 180, Qt.AspectRatioMode.KeepAspectRatio,
                                       Qt.TransformationMode.SmoothTransformation)
                self.left_robot_label.setPixmap(pixmap)
                self.left_robot_label.setText("")
        if self.right_robot_path:
            pixmap = QPixmap(self.right_robot_path)
            if not pixmap.isNull():
                pixmap = pixmap.scaled(180, 180, Qt.AspectRatioMode.KeepAspectRatio,
                                       Qt.TransformationMode.SmoothTransformation)
                self.right_robot_label.setPixmap(pixmap)
                self.right_robot_label.setText("")

        # Загрузка изображений для веб-стримера (BGR)
        if self.left_team_logo_path:
            img = cv2.imread(self.left_team_logo_path)
            if img is not None:
                self.left_team_logo_cv = img
        if self.right_team_logo_path:
            img = cv2.imread(self.right_team_logo_path)
            if img is not None:
                self.right_team_logo_cv = img
        if self.left_robot_path:
            img = cv2.imread(self.left_robot_path)
            if img is not None:
                self.left_robot_img_cv = img
        if self.right_robot_path:
            img = cv2.imread(self.right_robot_path)
            if img is not None:
                self.right_robot_img_cv = img

        # Загрузка дополнительных логотипов для правого верхнего угла
        if self.top_logo1_path:
            img = cv2.imread(self.top_logo1_path)
            if img is not None:
                self.top_logo1_cv = img
        if self.top_logo2_path:
            img = cv2.imread(self.top_logo2_path)
            if img is not None:
                self.top_logo2_cv = img

    def setup_camera(self):
        try:
            self.web_streamer = WebStreamer()
            self.web_streamer.start(port=5000, host='0.0.0.0')

            # Передаём начальную информацию
            timer_str = f"{self.remaining_time // 60:02d}:{self.remaining_time % 60:02d}"
            self.web_streamer.update_info(
                self.left_team_name, self.right_team_name,
                self.left_robot_name, self.right_robot_name,
                timer_str
            )
            # Передаём изображения (команд, роботов и дополнительные логотипы)
            update_kwargs = {}
            if hasattr(self, 'left_team_logo_cv'):
                update_kwargs['left_team_logo'] = self.left_team_logo_cv
            if hasattr(self, 'right_team_logo_cv'):
                update_kwargs['right_team_logo'] = self.right_team_logo_cv
            if hasattr(self, 'left_robot_img_cv'):
                update_kwargs['left_robot_img'] = self.left_robot_img_cv
            if hasattr(self, 'right_robot_img_cv'):
                update_kwargs['right_robot_img'] = self.right_robot_img_cv
            if hasattr(self, 'top_logo1_cv'):
                update_kwargs['top_logo1'] = self.top_logo1_cv
            if hasattr(self, 'top_logo2_cv'):
                update_kwargs['top_logo2'] = self.top_logo2_cv
            self.web_streamer.update_images(**update_kwargs)

            self.camera_worker = CameraWorker()
            self.camera_worker.set_web_streamer(self.web_streamer)
            self.camera_worker.frame_ready.connect(self.update_camera_frame)

            self.camera_thread = threading.Thread(
                target=self.camera_worker.start_camera,
                kwargs=self.camera_settings
            )
            self.camera_thread.daemon = True
            self.camera_thread.start()

            print("✅ Камера запущена, веб-трансляция на http://[ваш IP]:5000")
        except Exception as e:
            self.camera_label.setText("ОШИБКА КАМЕРЫ")
            print(f"Ошибка: {e}")

    def update_web_info(self):
        if self.web_streamer:
            timer_str = f"{self.remaining_time // 60:02d}:{self.remaining_time % 60:02d}"
            self.web_streamer.update_info(
                self.left_team_name, self.right_team_name,
                self.left_robot_name, self.right_robot_name,
                timer_str
            )

    def update_camera_frame(self, frame):
        try:
            if frame is not None:
                h, w, ch = frame.shape
                q_image = QImage(frame.data, w, h, ch * w, QImage.Format.Format_RGB888)
                pixmap = QPixmap.fromImage(q_image)
                scaled = pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding)
                x = (self.width() - scaled.width()) // 2
                y = (self.height() - scaled.height()) // 2
                self.camera_label.setPixmap(scaled)
                self.camera_label.setGeometry(x, y, scaled.width(), scaled.height())
                self.camera_label.setText("")
        except:
            pass

    def stop_camera(self):
        if self.camera_worker:
            self.camera_worker.stop_camera()
        if self.web_streamer:
            self.web_streamer.stop()

    def resizeEvent(self, event):
        self.camera_label.setGeometry(0, 0, self.width(), self.height())
        if hasattr(self, 'hud_panel'):
            self.hud_panel.setGeometry(self.width() // 2 - 600, 20, 1200, 120)
        if hasattr(self, 'left_robot_label'):
            left_container = self.left_robot_label.parent()
            if left_container:
                left_container.setGeometry(50, self.height() - 350, 250, 300)
        if hasattr(self, 'right_robot_label'):
            right_container = self.right_robot_label.parent()
            if right_container:
                right_container.setGeometry(self.width() - 300, self.height() - 350, 250, 300)
        if hasattr(self, 'timeout_label'):
            self.timeout_label.setGeometry(self.width() // 2 - 300, self.height() // 2 - 60, 600, 120)
        if hasattr(self, 'winner_label'):
            self.winner_label.setGeometry(self.width() // 2 - 300, self.height() // 2 - 60, 600, 120)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.stop_camera()
            self.close()
            if self.admin_panel:
                self.admin_panel.show()
        elif event.key() == Qt.Key.Key_R and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if self.camera_worker:
                self.camera_worker.start_recording()
        elif event.key() == Qt.Key.Key_S and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if self.camera_worker:
                self.camera_worker.stop_recording()
        elif event.key() == Qt.Key.Key_C and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if self.camera_worker:
                self.camera_worker.scan_devices()
                next_camera = (self.current_camera + 1) % 5
                self.camera_worker.switch_camera(next_camera)
                self.current_camera = next_camera

    def closeEvent(self, event):
        self.stop_camera()
        if self.admin_panel:
            self.admin_panel.show()
        event.accept()

    def update_timer(self):
        if self.remaining_time > 0 and not self.is_finished:
            self.remaining_time -= 1
            self.update_timer_label()
            self.timer_progress.setValue(self.remaining_time)
            if self.remaining_time == 0:
                self.timer.stop()
                self.timeout_label.show()
                self.is_finished = True

    def update_timer_label(self):
        minutes = self.remaining_time // 60
        seconds = self.remaining_time % 60
        self.timer_label.setText(f"{minutes:02}:{seconds:02}")


# ==================== ЗАПУСК ====================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    admin = AdminPanel()
    admin.show()
    sys.exit(app.exec())