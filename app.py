import sys
import cv2
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QPushButton, QLabel, QSystemTrayIcon, 
                               QMenu, QMessageBox, QComboBox, QGraphicsDropShadowEffect,
                               QDialog, QLineEdit, QFrame)
from PySide6.QtCore import Qt, QTimer, Signal, QObject, Slot
from PySide6.QtGui import QImage, QPixmap, QIcon, QPainter, QColor, QFont

from vision import VisionModule
from posture_analyzer import PostureAnalyzer
from supabase_mgr import SupabaseManager

class AlertWindow(QWidget):
    def __init__(self, message="警告"):
        super().__init__()
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(30, 30, 30, 30)
        
        self.label = QLabel(message)
        self.label.setStyleSheet("""
            QLabel {
                background-color: #ef4444; /* Tailwind red-500 */
                color: white;
                font-size: 24px;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
                font-weight: 700;
                padding: 24px 48px;
                border-radius: 16px;
                border: 1px solid #f87171; /* red-400 */
            }
        """)
        self.label.setAlignment(Qt.AlignCenter)
        
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(40)
        shadow.setColor(QColor(239, 68, 68, 100)) # red-500 shadow
        shadow.setOffset(0, 10)
        self.label.setGraphicsEffect(shadow)
        
        layout.addWidget(self.label)
        self.setLayout(layout)
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.close)
        
    def show_alert(self, timeout_ms=6000):
        screen = QApplication.primaryScreen().geometry()
        self.adjustSize()
        self.move((screen.width() - self.width()) // 2, int(screen.height() * 0.08)) 
        self.show()
        self.timer.start(timeout_ms)

class AuthDialog(QDialog):
    def __init__(self, supabase_mgr, parent=None):
        super().__init__(parent)
        self.sb = supabase_mgr
        self.setWindowTitle("登录 SitCare")
        self.setFixedWidth(380)
        self.setStyleSheet("""
            QDialog { 
                background-color: #ffffff; 
            }
            QLabel#Title {
                font-size: 24px; 
                font-weight: 700; 
                color: #0f172a; 
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                margin-bottom: 10px;
            }
            QLineEdit { 
                padding: 12px; 
                border: 1px solid #cbd5e1; 
                border-radius: 8px; 
                font-size: 14px; 
                background-color: #f8fafc;
                color: #0f172a;
            }
            QLineEdit:focus {
                border: 1px solid #3b82f6;
                background-color: #ffffff;
            }
            QPushButton#LoginBtn { 
                padding: 12px; 
                border-radius: 8px; 
                font-weight: 600; 
                font-size: 14px;
                background-color: #0f172a; 
                color: white; 
                border: none;
            }
            QPushButton#LoginBtn:hover { background-color: #334155; }
            QPushButton#RegBtn { 
                padding: 12px; 
                border-radius: 8px; 
                font-weight: 600; 
                font-size: 14px;
                background-color: transparent; 
                color: #3b82f6; 
                border: 1px solid #3b82f6;
            }
            QPushButton#RegBtn:hover { background-color: #eff6ff; }
        """)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(32, 40, 32, 40)
        layout.setSpacing(16)
        
        title = QLabel("欢迎使用 SitCare")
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
        self.status.setStyleSheet("color: #ef4444; font-size: 13px;")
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
        self.status.setText("正在验证...")
        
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
            self.status.setText("密码至少需要 6 位")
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
        self.setWindowTitle("坐姿卫士 (Sit Care)")
        self.resize(900, 700)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f8fafc; /* slate-50 */
            }
            QLabel {
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
                color: #0f172a;
            }
            QFrame#Card {
                background-color: #ffffff;
                border-radius: 16px;
                border: 1px solid #e2e8f0;
            }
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
        main_layout.setContentsMargins(32, 32, 32, 32)
        main_layout.setSpacing(24)
        
        # Header
        header_layout = QHBoxLayout()
        title_label = QLabel("Sit Care")
        title_label.setStyleSheet("font-size: 24px; font-weight: 800; color: #0f172a; letter-spacing: -0.5px;")
        
        self.pro_btn = QPushButton("🚀 升级到 Pro")
        self.pro_btn.setCursor(Qt.PointingHandCursor)
        self.pro_btn.setFixedHeight(36)
        self.pro_btn.setStyleSheet("""
            QPushButton {
                font-size: 13px; 
                font-weight: 700; 
                color: #6366f1; /* indigo-500 */
                background-color: #e0e7ff; /* indigo-100 */
                border: none;
                border-radius: 18px;
                padding: 0 20px;
            }
            QPushButton:hover {
                background-color: #c7d2fe; /* indigo-200 */
            }
        """)
        self.pro_btn.clicked.connect(self.activate_pro_dialog)
        
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.pro_btn)
        main_layout.addLayout(header_layout)
        
        # Video Card
        video_card = QFrame()
        video_card.setObjectName("Card")
        video_layout = QVBoxLayout()
        video_layout.setContentsMargins(8, 8, 8, 8)
        
        self.video_label = QLabel("正在启动摄像头...")
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setMinimumSize(640, 480)
        self.video_label.setStyleSheet("""
            QLabel {
                background-color: #f1f5f9; /* slate-100 */
                color: #64748b; /* slate-500 */
                font-size: 16px;
                font-weight: 500;
                border-radius: 12px;
            }
        """)
        video_layout.addWidget(self.video_label)
        video_card.setLayout(video_layout)
        
        # Add subtle shadow to video card
        video_shadow = QGraphicsDropShadowEffect(self)
        video_shadow.setBlurRadius(20)
        video_shadow.setColor(QColor(0, 0, 0, 10))
        video_shadow.setOffset(0, 4)
        video_card.setGraphicsEffect(video_shadow)
        
        main_layout.addWidget(video_card, stretch=1)
        
        # Controls Card
        controls_card = QFrame()
        controls_card.setObjectName("Card")
        controls_layout = QHBoxLayout()
        controls_layout.setContentsMargins(24, 20, 24, 20)
        controls_layout.setSpacing(20)
        
        self.calibrate_btn = QPushButton("记录基准坐姿")
        self.calibrate_btn.setCursor(Qt.PointingHandCursor)
        self.calibrate_btn.setFixedHeight(44)
        self.calibrate_btn.setStyleSheet("""
            QPushButton {
                font-size: 15px; 
                font-weight: 600; 
                background-color: #0f172a; /* slate-900 */
                color: white;
                border-radius: 8px;
                padding: 0 28px;
                border: none;
            }
            QPushButton:hover {
                background-color: #334155; /* slate-700 */
            }
            QPushButton:pressed {
                background-color: #000000;
            }
        """)
        self.calibrate_btn.clicked.connect(self.calibrate)
        
        self.status_label = QLabel("状态: 等待校准")
        self.status_label.setStyleSheet("font-size: 14px; color: #64748b; font-weight: 500;")
        
        settings_label = QLabel("容忍时间:")
        settings_label.setStyleSheet("font-size: 14px; font-weight: 500; color: #475569;")
        
        self.duration_combo = QComboBox()
        self.duration_combo.addItems(["1 分钟", "3 分钟", "5 分钟", "10 分钟"])
        self.duration_combo.setCurrentIndex(1)
        self.duration_combo.setFixedHeight(40)
        self.duration_combo.setCursor(Qt.PointingHandCursor)
        self.duration_combo.setStyleSheet("""
            QComboBox {
                font-size: 14px; 
                font-weight: 500;
                padding: 0 16px;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                background-color: #ffffff;
                color: #0f172a;
            }
            QComboBox::drop-down {
                border: none;
                width: 24px;
            }
            QComboBox:hover {
                border-color: #94a3b8;
            }
        """)
        self.duration_combo.currentIndexChanged.connect(self.update_duration)
        
        controls_layout.addWidget(self.calibrate_btn)
        controls_layout.addWidget(self.status_label)
        controls_layout.addStretch()
        controls_layout.addWidget(settings_label)
        controls_layout.addWidget(self.duration_combo)
        
        controls_card.setLayout(controls_layout)
        
        # Add subtle shadow to controls card
        controls_shadow = QGraphicsDropShadowEffect(self)
        controls_shadow.setBlurRadius(20)
        controls_shadow.setColor(QColor(0, 0, 0, 10))
        controls_shadow.setOffset(0, 4)
        controls_card.setGraphicsEffect(controls_shadow)
        
        main_layout.addWidget(controls_card)
        
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)
        
        self.current_landmarks = None
        self.alert_window = None
        
        self.setup_tray()
        self.vision.start()
        
    def setup_tray(self):
        self.tray = QSystemTrayIcon(self)
        
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QColor("#0f172a"))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(4, 4, 56, 56)
        painter.end()
        
        self.tray.setIcon(QIcon(pixmap))
        self.tray.setToolTip("Sit Care")
        
        menu = QMenu()
        menu.setStyleSheet("""
            QMenu {
                background-color: white;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 6px 0px;
            }
            QMenu::item {
                padding: 8px 32px;
                font-size: 14px;
                color: #0f172a;
                font-weight: 500;
            }
            QMenu::item:selected {
                background-color: #f1f5f9;
                color: #0f172a;
            }
        """)
        show_action = menu.addAction("显示主界面")
        show_action.triggered.connect(self.showNormal)
        
        menu.addSeparator()
        
        quit_action = menu.addAction("完全退出")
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
            status_text = f"状态: 正在监控中... | {'[Pro 模式]' if self.is_pro else '[基础版]'}"
            self.status_label.setText(status_text)
            self.status_label.setStyleSheet("font-size: 14px; color: #10b981; font-weight: 600;") # emerald-500
        else:
            self.status_label.setText("状态: 请端正坐姿后点击校准")
            self.status_label.setStyleSheet("font-size: 14px; color: #f59e0b; font-weight: 600;") # amber-500

    @Slot(list)
    def show_alerts(self, alerts):
        message = "\n".join(alerts)
        if not self.alert_window:
            self.alert_window = AlertWindow(message)
        else:
            self.alert_window.label.setText(message)
            self.alert_window.adjustSize()
        self.alert_window.show_alert()

    def calibrate(self):
        if self.current_landmarks:
            if self.analyzer.calibrate(self.current_landmarks):
                QMessageBox.information(self, "校准成功", "基准坐姿已记录，开始后台监控！\n您可以关闭此窗口，应用将在系统托盘继续运行。")
        else:
            QMessageBox.warning(self, "校准失败", "未能检测到人体特征，请确保您在摄像头画面内。")
            
    def closeEvent(self, event):
        event.ignore()
        self.hide()
        self.tray.showMessage("Sit Care", "已最小化到系统托盘，继续后台监控。", QSystemTrayIcon.Information, 2000)
        
    def update_duration(self, index):
        if not self.is_pro:
            QMessageBox.warning(self, "专业版功能", "自定义容忍时间是 Pro 版专属功能。\n当前已锁定为默认的 3 分钟。")
            self.duration_combo.setCurrentIndex(1)
            return
            
        minutes_map = [1, 3, 5, 10]
        mins = minutes_map[index]
        self.analyzer.bad_posture_threshold = mins * 60
        QMessageBox.information(self, "设置已更新", f"已将不良姿势容忍时间设置为 {mins} 分钟。")

    def activate_pro_dialog(self):
        if self.is_pro:
            QMessageBox.information(self, "已激活", "您已处于 Pro 专业版模式，感谢支持！")
            return
            
        if not self.sb_mgr.user:
            dialog = AuthDialog(self.sb_mgr, self)
            if dialog.exec():
                self.sync_pro_status()
        else:
            self.sync_pro_status()
            if not self.is_pro:
                QMessageBox.information(self, "获取 Pro", "您的账号尚未开通 Pro 版。\n请前往官网进行购买，支付后点击此按钮刷新状态。")

    def sync_pro_status(self):
        if self.sb_mgr.user:
            self.is_pro = self.sb_mgr.get_pro_status()
            if self.is_pro:
                self.pro_btn.setText("✨ 专业版已激活")
                self.pro_btn.setStyleSheet("""
                    QPushButton {
                        font-size: 13px; font-weight: 700; color: #0f172a;
                        background-color: #f1f5f9; border: 1px solid #e2e8f0;
                        border-radius: 18px; padding: 0 20px;
                    }
                """)
            else:
                self.pro_btn.setText("🚀 升级到 Pro")

    def quit_app(self):
        self.vision.stop()
        QApplication.quit()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    font = app.font()
    font.setFamily("-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif")
    app.setFont(font)
    
    app.setQuitOnLastWindowClosed(False)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
