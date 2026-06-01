import sys
import json
from PyQt5.QtWidgets import (QApplication, QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QTabWidget, QMessageBox, QFrame)
from PyQt5.QtCore import Qt, QUrl
from PyQt5.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply
from config import API_BASE_URL
from mainFrame.mainWindow import MainWindow


class LoginWindow(QDialog):
    def __init__(self, open_main_window=True, parent=None):
        super().__init__(parent)
        self.user_info = None
        self.offline_mode = False
        self.open_main_window = open_main_window
        self.nam = QNetworkAccessManager(self)
        self._init_ui()

    def _init_ui(self):
        self.setWindowTitle('数据结构与算法可视化学习平台')
        self.setFixedSize(520, 650)
        self._center_window()

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(50, 50, 50, 50)
        main_layout.setSpacing(25)

        title_label = QLabel('数据结构与算法可视化')
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet('''
            QLabel {
                font-size: 26px;
                font-weight: bold;
                color: #667eea;
            }
        ''')
        main_layout.addWidget(title_label)

        subtitle_label = QLabel('Interactive Learning Platform')
        subtitle_label.setAlignment(Qt.AlignCenter)
        subtitle_label.setStyleSheet('''
            QLabel {
                font-size: 16px;
                color: #64748b;
            }
        ''')
        main_layout.addWidget(subtitle_label)

        main_layout.addSpacing(30)

        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet('''
            QTabWidget::pane {
                border: 1px solid #e2e8f0;
                border-radius: 10px;
                background: white;
            }
            QTabBar::tab {
                background: #f8fafc;
                color: #64748b;
                padding: 12px 30px;
                font-size: 15px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                border: 1px solid #e2e8f0;
                min-width: 80px;
            }
            QTabBar::tab:selected {
                background: #667eea;
                color: white;
            }
        ''')

        self.login_tab = QWidget()
        self._setup_login_tab()
        self.tab_widget.addTab(self.login_tab, '登录')

        self.register_tab = QWidget()
        self._setup_register_tab()
        self.tab_widget.addTab(self.register_tab, '注册')

        main_layout.addWidget(self.tab_widget)

        main_layout.addSpacing(30)

        self.offline_btn_layout = QHBoxLayout()
        self.offline_btn_layout.setAlignment(Qt.AlignCenter)
        
        self.offline_btn = QPushButton('🔌 离线模式')
        self.offline_btn.setFixedSize(420, 52)
        self.offline_btn.setStyleSheet('''
            QPushButton {
                background: #f1f5f9;
                color: #475569;
                border: 2px solid #cbd5e1;
                border-radius: 10px;
                padding: 14px;
                font-size: 16px;
                font-weight: 500;
            }
            QPushButton:hover {
                background: #e2e8f0;
                border-color: #94a3b8;
            }
        ''')
        self.offline_btn.clicked.connect(self._enter_offline_mode)
        self.offline_btn_layout.addWidget(self.offline_btn)
        main_layout.addLayout(self.offline_btn_layout)
        
        if not self.open_main_window:
            self.offline_btn.hide()

        main_layout.addSpacing(10)

        self.status_label = QLabel('')
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet('color: #ef4444; font-size: 14px;')
        main_layout.addWidget(self.status_label)

    def _center_window(self):
        screen = QApplication.desktop().screenGeometry()
        size = self.geometry()
        self.move((screen.width() - size.width()) // 2, (screen.height() - size.height()) // 2)

    def _setup_login_tab(self):
        layout = QVBoxLayout(self.login_tab)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)
        layout.setAlignment(Qt.AlignHCenter)

        username_row = QHBoxLayout()
        username_row.setSpacing(10)
        username_row.setAlignment(Qt.AlignVCenter)
        
        username_label = QLabel('用户名：')
        username_label.setStyleSheet('color: #334155; font-weight: 500; font-size: 15px;')
        username_label.setFixedWidth(70)
        username_row.addWidget(username_label)

        self.login_username = QLineEdit()
        self.login_username.setPlaceholderText('请输入用户名')
        self.login_username.setFixedSize(250, 46)
        self.login_username.setStyleSheet('''
            QLineEdit {
                padding: 10px 14px;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                font-size: 15px;
            }
            QLineEdit:focus {
                border: 2px solid #667eea;
            }
        ''')
        username_row.addWidget(self.login_username)
        layout.addLayout(username_row)

        password_row = QHBoxLayout()
        password_row.setSpacing(10)
        password_row.setAlignment(Qt.AlignVCenter)
        
        password_label = QLabel('密  码：')
        password_label.setStyleSheet('color: #334155; font-weight: 500; font-size: 15px;')
        password_label.setFixedWidth(70)
        password_row.addWidget(password_label)

        self.login_password = QLineEdit()
        self.login_password.setPlaceholderText('请输入密码')
        self.login_password.setEchoMode(QLineEdit.Password)
        self.login_password.setFixedSize(250, 46)
        self.login_password.setStyleSheet('''
            QLineEdit {
                padding: 10px 14px;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                font-size: 15px;
            }
            QLineEdit:focus {
                border: 2px solid #667eea;
            }
        ''')
        password_row.addWidget(self.login_password)
        layout.addLayout(password_row)

        layout.addSpacing(30)

        login_btn = QPushButton('登 录')
        login_btn.setFixedSize(320, 52)
        login_btn.setStyleSheet('''
            QPushButton {
                background: #667eea;
                color: white;
                border: none;
                border-radius: 10px;
                padding: 14px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #5a67d8;
            }
        ''')
        login_btn.clicked.connect(self._handle_login)
        layout.addWidget(login_btn)

    def _setup_register_tab(self):
        layout = QVBoxLayout(self.register_tab)
        layout.setContentsMargins(40, 25, 40, 25)
        layout.setSpacing(15)
        layout.setAlignment(Qt.AlignHCenter)

        username_row = QHBoxLayout()
        username_row.setSpacing(10)
        username_row.setAlignment(Qt.AlignVCenter)
        
        username_label = QLabel('用户名：')
        username_label.setStyleSheet('color: #334155; font-weight: 500; font-size: 15px;')
        username_label.setFixedWidth(70)
        username_row.addWidget(username_label)

        self.reg_username = QLineEdit()
        self.reg_username.setPlaceholderText('请输入用户名')
        self.reg_username.setFixedSize(250, 42)
        self.reg_username.setStyleSheet('''
            QLineEdit {
                padding: 10px 14px;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                font-size: 15px;
            }
            QLineEdit:focus {
                border: 2px solid #667eea;
            }
        ''')
        username_row.addWidget(self.reg_username)
        layout.addLayout(username_row)

        password_row = QHBoxLayout()
        password_row.setSpacing(10)
        password_row.setAlignment(Qt.AlignVCenter)
        
        password_label = QLabel('密  码：')
        password_label.setStyleSheet('color: #334155; font-weight: 500; font-size: 15px;')
        password_label.setFixedWidth(70)
        password_row.addWidget(password_label)

        self.reg_password = QLineEdit()
        self.reg_password.setPlaceholderText('请输入密码')
        self.reg_password.setEchoMode(QLineEdit.Password)
        self.reg_password.setFixedSize(250, 42)
        self.reg_password.setStyleSheet('''
            QLineEdit {
                padding: 10px 14px;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                font-size: 15px;
            }
            QLineEdit:focus {
                border: 2px solid #667eea;
            }
        ''')
        password_row.addWidget(self.reg_password)
        layout.addLayout(password_row)

        confirm_row = QHBoxLayout()
        confirm_row.setSpacing(10)
        confirm_row.setAlignment(Qt.AlignVCenter)
        
        confirm_label = QLabel('确认密码：')
        confirm_label.setStyleSheet('color: #334155; font-weight: 500; font-size: 15px;')
        confirm_label.setFixedWidth(70)
        confirm_row.addWidget(confirm_label)

        self.reg_confirm_password = QLineEdit()
        self.reg_confirm_password.setPlaceholderText('请再次输入密码')
        self.reg_confirm_password.setEchoMode(QLineEdit.Password)
        self.reg_confirm_password.setFixedSize(250, 42)
        self.reg_confirm_password.setStyleSheet('''
            QLineEdit {
                padding: 10px 14px;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                font-size: 15px;
            }
            QLineEdit:focus {
                border: 2px solid #667eea;
            }
        ''')
        confirm_row.addWidget(self.reg_confirm_password)
        layout.addLayout(confirm_row)

        layout.addSpacing(25)

        register_btn = QPushButton('注 册')
        register_btn.setFixedSize(320, 52)
        register_btn.setStyleSheet('''
            QPushButton {
                background: #10b981;
                color: white;
                border: none;
                border-radius: 10px;
                padding: 14px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #059669;
            }
        ''')
        register_btn.clicked.connect(self._handle_register)
        layout.addWidget(register_btn)

    def _handle_login(self):
        username = self.login_username.text().strip()
        password = self.login_password.text().strip()

        if not username or not password:
            self.status_label.setText('请输入用户名和密码')
            return

        self.status_label.setText('')

        url = QUrl(f'{API_BASE_URL}/api/login')
        request = QNetworkRequest(url)
        request.setHeader(QNetworkRequest.ContentTypeHeader, 'application/json')

        data = json.dumps({
            'username': username,
            'password': password
        }).encode('utf-8')

        reply = self.nam.post(request, data)
        reply.finished.connect(lambda: self._on_login_finished(reply))

    def _on_login_finished(self, reply):
        if reply.error() == QNetworkReply.NoError:
            response = json.loads(str(reply.readAll().data().decode()))
            if response.get('code') == 200:
                self.user_info = {
                    'user_id': response.get('user_id'),
                    'username': response.get('username')
                }
                QMessageBox.information(self, '成功', '登录成功！')
                # 统一调用窗口打开逻辑，自动处理对话框/独立窗口模式
                self._open_main_window()
            else:
                self.status_label.setText(response.get('msg', '登录失败'))
        else:
            self.status_label.setText('无法连接到服务器，请检查服务是否启动')
        reply.deleteLater()

    def _handle_register(self):
        username = self.reg_username.text().strip()
        password = self.reg_password.text().strip()
        confirm_pwd = self.reg_confirm_password.text().strip()

        if not username or not password:
            self.status_label.setText('请输入用户名和密码')
            return

        if password != confirm_pwd:
            self.status_label.setText('两次输入的密码不一致')
            return

        self.status_label.setText('')

        url = QUrl(f'{API_BASE_URL}/api/register')
        request = QNetworkRequest(url)
        request.setHeader(QNetworkRequest.ContentTypeHeader, 'application/json')

        data = json.dumps({
            'username': username,
            'password': password
        }).encode('utf-8')

        reply = self.nam.post(request, data)
        reply.finished.connect(lambda: self._on_register_finished(reply))

    def _on_register_finished(self, reply):
        if reply.error() == QNetworkReply.NoError:
            response = json.loads(str(reply.readAll().data().decode()))
            if response.get('code') == 200:
                QMessageBox.information(self, '成功', '注册成功！请登录')
                self.tab_widget.setCurrentIndex(0)
                self.login_username.setText(self.reg_username.text())
                self.reg_username.clear()
                self.reg_password.clear()
                self.reg_confirm_password.clear()
            else:
                self.status_label.setText(response.get('msg', '注册失败'))
        else:
            self.status_label.setText('无法连接到服务器，请检查服务是否启动')
        reply.deleteLater()

    def _enter_offline_mode(self):
        self.offline_mode = True
        self._open_main_window()

    def _open_main_window(self):
        if not self.open_main_window:
            self.accept()
        else:
            self.main_window = MainWindow()
            if self.user_info:
                self.main_window.set_user_info(self.user_info)
            self.main_window.show()
            self.close()
