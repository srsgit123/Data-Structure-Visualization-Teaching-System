import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QPalette, QColor
from auth.login_window import LoginWindow

if __name__ == '__main__':
    app = QApplication(sys.argv)
    
    app.setStyle('Fusion')
    
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(248, 250, 252))
    palette.setColor(QPalette.WindowText, QColor(51, 51, 51))
    app.setPalette(palette)
    
    login_window = LoginWindow()
    login_window.show()
    sys.exit(app.exec_())
