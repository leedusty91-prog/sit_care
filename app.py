import sys
import cv2
import webbrowser
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QPushButton, QLabel, QSystemTrayIcon, 
                               QMenu, QMessageBox, QComboBox, QGraphicsDropShadowEffect,
                               QDialog, QLineEdit, QFrame)
from PySide6.QtCore import Qt, QTimer, Signal, QObject, Slot
from PySide6.QtGui import QImage, QPixmap, QIcon, QPainter, QColor, QFont

from vision import VisionModule
from posture_analyzer import PostureAnalyzer
from supabase_mgr import SupabaseManager

# --- 主题配色方案 (Cat-Themed Fresh Palette) ---
COLOR_PRIMARY = "#FF9D6C"  # 橘猫橙
COLOR_SECONDARY = "#FFB7B2" # 萌粉
COLOR_BG = "#FFFBF5"       # 奶油白
COLOR_CARD = "#FFFFFF"     # 纯洁白
COLOR_BORDER = "#FFE5D9"   # 浅桃色
COLOR_TEXT = "#4A4A4A"     # 炭灰色
COLOR_TEXT_LIGHT = "#8E8E8E" # 浅灰
COLOR_SUCCESS = "#88D8B0"  # 薄荷绿
COLOR_ALERT = "#FF7E67"    # 暖珊瑚红

class AlertWindow(QWidget):
    def __init__(self, message="警告"):
        super().__init__()
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(30, 30, 30, 30)
        
        self.label = QLabel(message)
        self.label.setStyleSheet(f"""
            QLabel {{
                background-color: {COLOR_ALERT};
                color: white;
                font-size: 22px;
                font-family: "Microsoft YaHei", sans-serif;
                font-weight: 700;
                padding: 24px 48px;
                border-radius: 24px;
                border: 2px solid #FFFFFF;
            }}
        """)
        self.label.setAlignment(Qt.AlignCenter)
        
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(30)
        shadow.setColor(QColor(255, 126, 103, 120)) 
        shadow.setOffset(0, 8)
        self.label.setGraphicsEffect(shadow)
        
        layout.addWidget(self.label)
        self.setLayout(layout)
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.close)
        
    def show_alert(self, timeout_ms=6000):
        screen = QApplication.primaryScreen().geometry()
        self.adjustSize()
        self.move((screen.width() - self.width()) // 2, int(screen.height() * 0.12)) 
        self.show()
        self.timer.start(timeout_ms)

class AuthDialog(QDialog):
    def __init__(self, supabase_mgr, parent=None):
        super().__init__(parent)
        self.sb = supabase_mgr
        self.setWindowTitle("🐾 登录 SitCare")
        self.setFixedWidth(380)
        self.setStyleSheet(f"""
            QDialog {{ 
                background-color: {COLOR_BG}; 
            }}
            QLabel#Title {{
                font-size: 22px; 
                font-weight: 700; 
                color: {COLOR_TEXT}; 
                margin-bottom: 5px;
            }}
            QLineEdit {{ 
                padding: 12px; 
                border: 2px solid {COLOR_BORDER}; 
                border-radius: 12px; 
                font-size: 14px; 
                background-color: {COLOR_CARD};
                color: {COLOR_TEXT};
            }}
            QLineEdit:focus {{
                border: 2px solid {COLOR_PRIMARY};
            }}
            QPushButton#LoginBtn {{ 
                padding: 12px; 
                border-radius: 12px; 
                font-weight: 700; 
                font-size: 14px;
                background-color: {COLOR_PRIMARY}; 
                color: white; 
                border: none;
            }}
            QPushButton#LoginBtn:hover {{ background-color: #FFB08E; }}
            QPushButton#RegBtn {{ 
                padding: 12px; 
                border-radius: 12px; 
                font-weight: 700; 
                font-size: 14px;
                background-color: transparent; 
                color: {COLOR_PRIMARY}; 
                border: 2px solid {COLOR_PRIMARY};
            }}
            QPushButton#RegBtn:hover {{ background-color: #FFF0E9; }}
        """)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(35, 45, 35, 45)
        layout.setSpacing(18)
        
        title = QLabel("喵！欢迎回来")
        title.setObjectName("Title")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("邮箱地址")
        layout.addWidget(self.email_input)
        
        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("密码")
        self.pass_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.pass_input)
        
        self.login_btn = QPushButton("登录")
        self.login_btn.setObjectName("LoginBtn")
        self.login_btn.setCursor(Qt.PointingHandCursor)
        self.login_btn.clicked.connect(self.handle_login)
        layout.addWidget(self.login_btn)
        
        self.reg_btn = QPushButton("注册新账号")
        self.reg_btn.setObjectName("RegBtn")
        self.reg_btn.setCursor(Qt.PointingHandCursor)
        self.reg_btn.clicked.connect(self.handle_register)
        layout.addWidget(self.reg_btn)
        
        self.status = QLabel("")
        self.status.setStyleSheet(f"color: {COLOR_ALERT}; font-size: 13px; font-weight: 600;")
        self.status.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status)
        
        self.setLayout(layout)
        self.success = False

    def handle_login(self):
        email = self.email_input.text()
        password = self.pass_input.text()
        if not email or not password:
            self.status.setText("请输入邮箱和密码")
            return
            
        self.login_btn.setEnabled(False)
        self.status.setText("正在验证中...")
        
        success, msg = self.sb.login(email, password)
        if success:
            self.success = True
            self.accept()
        else:
            self.status.setText(f"登录失败: {msg}")
            self.login_btn.setEnabled(True)

    def handle_register(self):
        email = self.email_input.text()
        password = self.pass_input.text()
        if len(password) < 6:
            self.status.setText("密码至少需要 6 位喵")
            return
            
        success, msg = self.sb.register(email, password)
        if success:
            QMessageBox.information(self, "注册成功", "请查看您的邮箱进行验证，验证后即可登录。")
        else:
            self.status.setText(f"注册失败: {msg}")

class SignalBridge(QObject):
    update_frame = Signal(QImage)
    alert_triggered = Signal(list)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("坐姿卫士 (Sit Care) 🐱")
        self.setWindowIcon(QIcon("icon.ico"))
        self.resize(960, 720)
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {COLOR_BG};
            }}
            QLabel {{
                font-family: "Microsoft YaHei UI", sans-serif;
                color: {COLOR_TEXT};
            }}
            QFrame#Card {{
                background-color: {COLOR_CARD};
                border-radius: 24px;
                border: 2px solid {COLOR_BORDER};
            }}
        """)
        
        self.analyzer = PostureAnalyzer()
        self.sb_mgr = SupabaseManager()
        self.signals = SignalBridge()
        self.signals.update_frame.connect(self.update_image)
        self.signals.alert_triggered.connect(self.show_alerts)
        
        self.is_pro = False
        self.vision = VisionModule(self.process_frame)
        
        central_widget = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(32, 28, 32, 32)
        main_layout.setSpacing(24)
        
        # Header
        header_layout = QHBoxLayout()
        title_label = QLabel("Sit Care 🐱")
        title_label.setStyleSheet(f"font-size: 26px; font-weight: 800; color: {COLOR_PRIMARY}; letter-spacing: -0.5px;")
        
        self.pro_btn = QPushButton("✨ 升级到 Pro 🐾")
        self.pro_btn.setCursor(Qt.PointingHandCursor)
        self.pro_btn.setFixedHeight(38)
        self.update_pro_button_style()
        self.pro_btn.clicked.connect(self.activate_pro_dialog)
        
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.pro_btn)
        main_layout.addLayout(header_layout)
        
        # Video Card
        video_card = QFrame()
        video_card.setObjectName("Card")
        video_layout = QVBoxLayout()
        video_layout.setContentsMargins(12, 12, 12, 12)
        
        self.video_label = QLabel("正在呼唤摄像头猫猫...")
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setMinimumSize(640, 480)
        self.video_label.setStyleSheet(f"""
            QLabel {{
                background-color: #FFFDF9;
                color: {COLOR_TEXT_LIGHT};
                font-size: 16px;
                font-weight: 500;
                border-radius: 18px;
            }}
        """)
        video_layout.addWidget(self.video_label)
        video_card.setLayout(video_layout)
        
        # Add soft shadow to video card
        video_shadow = QGraphicsDropShadowEffect(self)
        video_shadow.setBlurRadius(25)
        video_shadow.setColor(QColor(255, 157, 108, 30))
        video_shadow.setOffset(0, 6)
        video_card.setGraphicsEffect(video_shadow)
        
        main_layout.addWidget(video_card, stretch=1)
        
        # Controls Card
        controls_card = QFrame()
        controls_card.setObjectName("Card")
        controls_layout = QHBoxLayout()
        controls_layout.setContentsMargins(28, 22, 28, 22)
        controls_layout.setSpacing(24)
        
        self.calibrate_btn = QPushButton("🐾 记录基准坐姿")
        self.calibrate_btn.setCursor(Qt.PointingHandCursor)
        self.calibrate_btn.setFixedHeight(48)
        self.calibrate_btn.setStyleSheet(f"""
            QPushButton {{
                font-size: 15px; 
                font-weight: 700; 
                background-color: {COLOR_PRIMARY}; 
                color: white;
                border-radius: 24px;
                padding: 0 32px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: #FFB08E;
            }}
            QPushButton:pressed {{
                background-color: #FF8B5A;
            }}
        """)
        self.calibrate_btn.clicked.connect(self.calibrate)
        
        self.status_label = QLabel("状态: 喵？等待校准中")
        self.status_label.setStyleSheet(f"font-size: 14px; color: {COLOR_TEXT_LIGHT}; font-weight: 600;")
        
        settings_label = QLabel("容忍时间:")
        settings_label.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {COLOR_TEXT};")
        
        self.duration_combo = QComboBox()
        self.duration_combo.addItems(["1 分钟", "3 分钟", "5 分钟", "10 分钟"])
        self.duration_combo.setCurrentIndex(1)
        self.duration_combo.setFixedHeight(42)
        self.duration_combo.setCursor(Qt.PointingHandCursor)
        self.duration_combo.setStyleSheet(f"""
            QComboBox {{
                font-size: 14px; 
                font-weight: 600;
                padding: 0 18px;
                border: 2px solid {COLOR_BORDER};
                border-radius: 15px;
                background-color: {COLOR_CARD};
                color: {COLOR_TEXT};
            }}
            QComboBox::drop-down {{
                border: none;
                width: 28px;
            }}
            QComboBox:hover {{
                border-color: {COLOR_PRIMARY};
            }}
        """)
        self.duration_combo.currentIndexChanged.connect(self.update_duration)
        
        controls_layout.addWidget(self.calibrate_btn)
        controls_layout.addWidget(self.status_label)
        controls_layout.addStretch()
        controls_layout.addWidget(settings_label)
        controls_layout.addWidget(self.duration_combo)
        
        controls_card.setLayout(controls_layout)
        
        # Add soft shadow to controls card
        controls_shadow = QGraphicsDropShadowEffect(self)
        controls_shadow.setBlurRadius(25)
        controls_shadow.setColor(QColor(255, 157, 108, 30))
        controls_shadow.setOffset(0, 6)
        controls_card.setGraphicsEffect(controls_shadow)
        
        main_layout.addWidget(controls_card)
        
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)
        
        self.current_landmarks = None
        self.alert_window = None
        
        self.setup_tray()
        self.vision.start()
        
    def update_pro_button_style(self):
        if self.is_pro:
            self.pro_btn.setText("✨ 专业版已激活 🐱")
            self.pro_btn.setStyleSheet(f"""
                QPushButton {{
                    font-size: 13px; font-weight: 700; color: {COLOR_TEXT};
                    background-color: {COLOR_BG}; border: 2px solid {COLOR_BORDER};
                    border-radius: 19px; padding: 0 20px;
                }}
            """)
        else:
            self.pro_btn.setText("🚀 升级到 Pro 🐾")
            self.pro_btn.setStyleSheet(f"""
                QPushButton {{
                    font-size: 13px; font-weight: 700; color: {COLOR_PRIMARY};
                    background-color: #FFF0E9; border: none;
                    border-radius: 19px; padding: 0 20px;
                }}
                QPushButton:hover {{
                    background-color: #FFE5D9;
                }}
            """)

    def setup_tray(self):
        self.tray = QSystemTrayIcon(self)
        self.tray.setIcon(QIcon("icon.ico"))
        self.tray.setToolTip("Sit Care 🐱")
        
        menu = QMenu()
        menu.setStyleSheet(f"""
            QMenu {{
                background-color: {COLOR_CARD};
                border: 2px solid {COLOR_BORDER};
                border-radius: 12px;
                padding: 8px 4px;
            }}
            QMenu::item {{
                padding: 10px 36px;
                font-size: 14px;
                color: {COLOR_TEXT};
                font-weight: 600;
                border-radius: 8px;
                margin: 2px 4px;
            }}
            QMenu::item:selected {{
                background-color: #FFF0E9;
                color: {COLOR_PRIMARY};
            }}
        """)
        show_action = menu.addAction("显示主界面 🐱")
        show_action.triggered.connect(self.showNormal)
        
        menu.addSeparator()
        
        quit_action = menu.addAction("完全退出 🐾")
        quit_action.triggered.connect(self.quit_app)
        
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.tray_icon_activated)
        self.tray.show()

    def tray_icon_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.showNormal()
            self.activateWindow()

    def process_frame(self, landmarks, frame, is_new_analysis=True):
        if is_new_analysis:
            self.current_landmarks = landmarks
            
            alerts = self.analyzer.analyze(landmarks, is_pro=self.is_pro)
            if alerts:
                self.signals.alert_triggered.emit(alerts)
            
        if frame is not None:
            h, w, ch = frame.shape
            bytes_per_line = ch * w
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            qt_img = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
            self.signals.update_frame.emit(qt_img)

    @Slot(QImage)
    def update_image(self, qt_img):
        pixmap = QPixmap.fromImage(qt_img)
        scaled_pixmap = pixmap.scaled(self.video_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.video_label.setPixmap(scaled_pixmap)
        
        if self.analyzer.calibrated:
            status_text = f"状态: 正在监控中... | {'[Pro 猫猫模式]' if self.is_pro else '[基础版]'}"
            self.status_label.setText(status_text)
            self.status_label.setStyleSheet(f"font-size: 14px; color: {COLOR_SUCCESS}; font-weight: 700;")
        else:
            self.status_label.setText("状态: 请端正坐姿后点击校准 🐾")
            self.status_label.setStyleSheet(f"font-size: 14px; color: {COLOR_PRIMARY}; font-weight: 700;")

    @Slot(list)
    def show_alerts(self, alerts):
        message = "\n".join(alerts)
        if not self.alert_window:
            self.alert_window = AlertWindow(message)
        else:
            self.alert_window.label.setText(message)
            self.alert_window.adjustSize()
        self.alert_window.show_alert()

    def activate_pro_dialog(self):
        auth = AuthDialog(self.sb_mgr, self)
        if auth.exec():
            self.is_pro = self.sb_mgr.get_pro_status()
            self.update_pro_button_style()

    def calibrate(self):
        if self.current_landmarks:
            if self.analyzer.calibrate(self.current_landmarks):
                QMessageBox.information(self, "校准成功 🐱", "基准坐姿已记录，开始后台监控！\n您可以关闭此窗口，应用将在系统托盘继续运行。")
        else:
            QMessageBox.warning(self, "校准失败 😿", "未能检测到人体特征，请确保您在摄像头画面内。")
            
    def closeEvent(self, event):
        event.ignore()
        self.hide()
        self.tray.showMessage("Sit Care 🐱", "已最小化到系统托盘，继续后台监控。", QSystemTrayIcon.Information, 2000)
        
    def update_duration(self, index):
        minutes_map = [1, 3, 5, 10]
        mins = minutes_map[index]
        self.analyzer.bad_posture_threshold = mins * 60
        QMessageBox.information(self, "设置已更新 🐾", f"已将不良姿势容忍时间设置为 {mins} 分钟。")

    def open_support_page(self):
        webbrowser.open("https://sitcare.lemonsqueezy.com/checkout/buy/42db9b54-8c88-466c-bd4f-0ca1a6ea6e61")
        QMessageBox.information(self, "感谢支持 🐱", "感谢您使用并支持 Sit Care！您的打赏将帮助我们持续改进应用。")

    def quit_app(self):
        self.vision.stop()
        QApplication.quit()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    font = app.font()
    font.setFamily("Microsoft YaHei UI")
    app.setFont(font)
    
    app.setQuitOnLastWindowClosed(False)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
