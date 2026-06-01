from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QTabWidget


class MyQTab(QTabWidget):
    close_tab_signal = pyqtSignal(int)

    def __init__(self, parent=None):
        super(MyQTab, self).__init__(parent)
        self.setTabsClosable(True)
        self.tabCloseRequested.connect(self.close_tab)
        self.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                background: white;
            }
            QTabBar::tab {
                background: #f8fafc;
                color: #64748b;
                padding: 10px 20px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                margin-right: 4px;
                border: 1px solid #e2e8f0;
                border-bottom: none;
            }
            QTabBar::tab:selected {
                background: white;
                color: #667eea;
                font-weight: bold;
                border: 1px solid #e2e8f0;
                border-bottom: 1px solid white;
            }
            QTabBar::tab:hover:!selected {
                background: #e0e7ff;
                color: #667eea;
            }
        """)

    def close_tab(self, index):
        self.widget(index).deleteLater()
        self.removeTab(index)
        self.close_tab_signal.emit(index)
