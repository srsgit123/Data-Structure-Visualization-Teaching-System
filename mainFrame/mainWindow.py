from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QScrollArea, QFrame, QLabel, QStackedWidget,
                             QGroupBox)

from sort import *
from dataStructure import *
from dataStructure import custom_canvas
from match import *
from mainFrame import myWidget


class MainWindow(QMainWindow):
    def __init__(self):
        super(MainWindow, self).__init__()
        # Data
        self.tab_list = dict()
        self.user_info = None

        # UI
        self.nav_buttons = []
        self.content_stack = QStackedWidget()
        self.tab = myWidget.MyQTab()
        self.home_page = QWidget()
        
        self._init_ui()

    def _init_ui(self):
        self.setWindowTitle('数据结构与算法可视化学习平台')
        self.resize(1400, 900)
        self.setStyleSheet("""
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #f0f4f8, stop:1 #e2e8f0);
            }
        """)

        # 主布局
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 顶部标题栏
        title_bar = self._create_title_bar()
        main_layout.addWidget(title_bar)

        # 内容区域
        content_layout = QHBoxLayout()
        content_layout.setContentsMargins(20, 20, 20, 20)
        content_layout.setSpacing(20)

        # 添加左侧面板显示/隐藏切换按钮
        self.nav_toggle_btn = QPushButton('→')
        self.nav_toggle_btn.setStyleSheet("""
            QPushButton {
                background: #667eea;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px;
                font-size: 14px;
                font-weight: bold;
                min-width: 30px;
                max-width: 30px;
            }
            QPushButton:hover {
                background: #5a67d8;
            }
        """)
        self.nav_toggle_btn.clicked.connect(self.toggle_nav_panel)
        content_layout.addWidget(self.nav_toggle_btn)

        # 左侧导航面板
        self.nav_panel = self._create_nav_panel()
        content_layout.addWidget(self.nav_panel, 1)

        right_panel = self._create_right_panel()
        content_layout.addWidget(right_panel, 4)
        
        # 初始状态
        self.nav_panel_visible = True

        content_widget = QWidget()
        content_widget.setLayout(content_layout)
        main_layout.addWidget(content_widget)

        # 设置主窗口
        central_widget = QWidget()
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)

        # 信号机制
        self._linked_signal()
        self.show()

    def _create_title_bar(self):
        title_bar = QFrame()
        title_bar.setStyleSheet("""
            QFrame {
                background: white;
                border-bottom: 2px solid #e2e8f0;
            }
        """)
        title_bar.setFixedHeight(80)
        
        layout = QHBoxLayout()
        layout.setContentsMargins(30, 0, 30, 0)
        
        title = QLabel('📚 数据结构与算法可视化学习平台')
        title.setStyleSheet("""
            QLabel {
                color: #1e293b;
                font-size: 26px;
                font-weight: bold;
                font-family: 'Microsoft YaHei';
            }
        """)
        
        subtitle = QLabel('Data Structures & Algorithms Visualization Platform')
        subtitle.setStyleSheet("""
            QLabel {
                color: #64748b;
                font-size: 14px;
                font-family: 'Microsoft YaHei';
            }
        """)
        
        title_layout = QVBoxLayout()
        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)
        
        layout.addLayout(title_layout)
        layout.addStretch()
        
        self.login_btn = QPushButton('🔐 用户登录')
        self.login_btn.setStyleSheet("""
            QPushButton {
                background: #667eea;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: 500;
            }
            QPushButton:hover {
                background: #5a67d8;
            }
        """)
        self.login_btn.clicked.connect(self._show_login_window)
        layout.addWidget(self.login_btn)
        
        title_bar.setLayout(layout)
        return title_bar

    def _create_nav_panel(self):
        nav_panel = QFrame()
        nav_panel.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 12px;
            }
        """)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)

        # 自定义画布（最高优先级）
        canvas_btn = self._create_nav_button('🎨 自定义画布', '自定义画布')
        canvas_btn.setStyleSheet("""
            QPushButton {
                background: white;
                color: #1e293b;
                border: 3px solid #667eea;
                padding: 15px;
                border-radius: 10px;
                font-size: 16px;
                font-weight: bold;
                text-align: left;
            }
            QPushButton:hover {
                background: #f8fafc;
                border: 3px solid #5a67d8;
            }
        """)
        layout.addWidget(canvas_btn)

        # 数据结构模块
        ds_group = QGroupBox('📊 数据结构模块')
        ds_group.setStyleSheet("""
            QGroupBox {
                font-size: 16px;
                font-weight: bold;
                color: #667eea;
                border: 2px solid #e2e8f0;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        ds_layout = QVBoxLayout()
        ds_layout.setSpacing(8)
        
        ds_items = [
            ('🔗 链表', '链表'),
            ('📦 队列', '队列'),
            ('📚 栈', '栈'),
            ('🌳 树', '树'),
            ('🕸️ 图', '图')
        ]
        
        for text, key in ds_items:
            btn = self._create_nav_button(text, key)
            ds_layout.addWidget(btn)
        
        ds_group.setLayout(ds_layout)
        layout.addWidget(ds_group)

        # 算法模块
        algo_group = QGroupBox('⚡ 算法模块')
        algo_group.setStyleSheet("""
            QGroupBox {
                font-size: 16px;
                font-weight: bold;
                color: #764ba2;
                border: 2px solid #e2e8f0;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        algo_layout = QVBoxLayout()
        algo_layout.setSpacing(8)
        
        algo_items = [
            ('🫧 冒泡排序', '冒泡排序'),
            ('🎯 选择排序', '选择排序'),
            ('📝 插入排序', '插入排序'),
            ('🔀 归并排序', '归并排序'),
            ('⚡ 快速排序', '快速排序'),
            ('🎲 随机快速排序', '随机快速排序'),
            ('📊 计数排序', '计数排序'),
            ('🔢 基数排序', '基数排序'),
            ('🌲 二叉树', '二叉树'),
            ('🔍 朴素字符串匹配', '朴素字符串匹配'),
            ('💡 KMP算法', 'Knuth-Morris-Pratt算法')
        ]
        
        for text, key in algo_items:
            btn = self._create_nav_button(text, key)
            algo_layout.addWidget(btn)
        
        algo_group.setLayout(algo_layout)
        
        scroll = QScrollArea()
        scroll.setWidget(algo_group)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                width: 8px;
                background: #f1f5f9;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #cbd5e1;
                border-radius: 4px;
            }
        """)
        
        layout.addWidget(scroll, 1)
        nav_panel.setLayout(layout)
        return nav_panel

    def _create_nav_button(self, text, key):
        btn = QPushButton(text)
        btn.setStyleSheet("""
            QPushButton {
                background: #f8fafc;
                color: #475569;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 10px 15px;
                font-size: 14px;
                text-align: left;
            }
            QPushButton:hover {
                background: #e0e7ff;
                color: #667eea;
                border: 1px solid #667eea;
            }
            QPushButton:pressed {
                background: #c7d2fe;
            }
        """)
        btn.clicked.connect(lambda: self.clicked_nav(key))
        self.nav_buttons.append(btn)
        return btn

    def _create_right_panel(self):
        right_panel = QFrame()
        right_panel.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 12px;
            }
        """)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.tab)
        
        right_panel.setLayout(layout)
        return right_panel

    def _linked_signal(self):
        """
        绑定各种信号

        :return: None
        """
        # 连接关闭页面的信号
        self.tab.close_tab_signal.connect(self.close_tab)

    def clicked_nav(self, item_name):
        """
        点击导航按钮的响应事件

        :param item_name: 功能项名称
        :return: None
        """
        if item_name in self.tab_list:
            self.tab.setCurrentIndex(self.tab_list[item_name])
            return

        if item_name == '链表':
            tab = linkedList.LinkedList()
            self.tab.addTab(tab, '链表')
        elif item_name == '队列':
            tab = my_queue.Queue()
            self.tab.addTab(tab, '队列')
        elif item_name == '栈':
            tab = my_stack.Stack()
            self.tab.addTab(tab, '栈')
        elif item_name == '树':
            tab = tree.TreeWidget()
            self.tab.addTab(tab, '树')
        elif item_name == '图':
            tab = graph.MW()
            self.tab.addTab(tab, '图')
        elif item_name == '自定义画布':
            tab = custom_canvas.CustomCanvasWidget(user_info=self.user_info)
            self.tab.addTab(tab, '自定义画布')
        elif item_name == '二叉树':
            tab = double_tree.DbTWidget()
            self.tab.addTab(tab, '二叉树')
        elif item_name == '冒泡排序':
            tab = sort.BubbleSortView()
            self.tab.addTab(tab, '冒泡排序')
        elif item_name == '选择排序':
            tab = sort.SelectSortView()
            self.tab.addTab(tab, '选择排序')
        elif item_name == '插入排序':
            tab = sort.InsertSortView()
            self.tab.addTab(tab, '插入排序')
        elif item_name == '归并排序':
            tab = sort.MergeSortView()
            self.tab.addTab(tab, '归并排序')
        elif item_name == '快速排序':
            tab = sort.QuickSortView()
            self.tab.addTab(tab, '快速排序')
        elif item_name == '随机快速排序':
            tab = sort.RandomQuickSortView()
            self.tab.addTab(tab, '随机快速排序')
        elif item_name == '计数排序':
            tab = sort.CountSortView()
            self.tab.addTab(tab, '计数排序')
        elif item_name == '基数排序':
            tab = sort.RadixSortView()
            self.tab.addTab(tab, '基数排序')
        elif item_name == '朴素字符串匹配':
            tab = simple.SimpleMatch()
            self.tab.addTab(tab, '朴素字符串匹配')
        elif item_name == 'Knuth-Morris-Pratt算法':
            tab = kmp.KMPMatch()
            self.tab.addTab(tab, 'KMP算法')
        else:
            return

        self.tab_list[item_name] = self.tab.count() - 1
        self.tab.setCurrentIndex(self.tab.count() - 1)

    def close_tab(self, index):
        """
        关闭选项卡时处理事务

        :param index: 关闭页面的下标
        :return: None
        """
        for i in self.tab_list:
            if self.tab_list[i] == index:
                self.tab_list.pop(i)
                break

        for i in self.tab_list:
            if self.tab_list[i] > index:
                self.tab_list[i] -= 1
                
    def toggle_nav_panel(self):
        """
        切换左侧导航面板的显示/隐藏状态

        :return: None
        """
        if self.nav_panel_visible:
            # 隐藏左侧面板
            self.nav_panel.hide()
            self.nav_toggle_btn.setText('←')
            self.nav_panel_visible = False
        else:
            # 显示左侧面板
            self.nav_panel.show()
            self.nav_toggle_btn.setText('→')
            self.nav_panel_visible = True

    def set_user_info(self, user_info):
        """
        设置登录用户信息
        :param user_info: 包含user_id和username的字典
        """
        self.user_info = user_info
        self.setWindowTitle(f'数据结构与算法可视化学习平台 - 用户: {user_info.get("username", "")}')
        self.login_btn.setText(f'👤 {user_info.get("username", "")}')
        self.login_btn.setEnabled(False)
        self.login_btn.setStyleSheet("""
            QPushButton {
                background: #10b981;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: 500;
            }
        """)

    def _show_login_window(self):
        """
        显示登录窗口
        """
        from auth.login_window import LoginWindow
        self.login_window = LoginWindow(open_main_window=False)
        self.login_window.exec_()
        
        if self.login_window.user_info:
            self.set_user_info(self.login_window.user_info)
