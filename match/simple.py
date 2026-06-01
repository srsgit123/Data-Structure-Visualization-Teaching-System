import time
import threading

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QFont, QTextCursor
from PyQt5.QtWidgets import QLabel

from match import my_string


class SimpleMatch(my_string.AnimationWidget):
    style_signal = pyqtSignal(int, str)
    text_signal = pyqtSignal(str)
    text_move_cursor_signal = pyqtSignal()
    btn_enable_signal = pyqtSignal(bool)
    arrow_style_signal = pyqtSignal(str)

    def __init__(self, parent=None):
        super(SimpleMatch, self).__init__(parent=parent)
        label_list = [
            QLabel('i 从 T串左侧 到 T串右侧'),
            QLabel('    j 从 P串左侧 到 P串右侧'),
            QLabel('        if str[i] == str[j] 则 j向右移动'),
            QLabel('        否则 i向右移动，j回到P串首位')
        ]
        font = QFont()
        font.setPointSize(13)
        for i in label_list:
            i.setFont(font)
        self.text_list = label_list
        for i in label_list:
            self.text_widget.layout().addWidget(i)

        self._stop_flag = False
        self.style_signal.connect(self._on_style_change)
        self.text_signal.connect(self._on_text_change)
        self.text_move_cursor_signal.connect(self._on_text_move_cursor)
        self.btn_enable_signal.connect(self._on_btn_enable)
        self.arrow_style_signal.connect(self._on_arrow_style)

    def _on_style_change(self, index, style):
        self.text_list[index].setStyleSheet(style)

    def _on_text_change(self, text):
        self.text_view.append(text)

    def _on_text_move_cursor(self):
        self.text_view.moveCursor(QTextCursor.End)

    def _on_btn_enable(self, enabled):
        self.button1.setEnabled(enabled)
        self.button2.setEnabled(enabled)
        self.button3.setEnabled(enabled)

    def _on_arrow_style(self, style_name):
        if style_name == 'green':
            self.animation_widget.set_arrow_btn_green()
        elif style_name == 'red':
            self.animation_widget.set_arrow_btn_red()

    def closeEvent(self, event):
        self._stop_flag = True
        super().closeEvent(event)

    def matching(self):
        for i in range(len(self.t_str) - len(self.p_str) + 1):
            if self._stop_flag:
                break
            self.style_signal.emit(0, 'background-color: rgb(0, 191, 255)')
            time.sleep(self.animation_widget.act_speed / 1000)
            self.style_signal.emit(0, '')
            flag = True
            for j in range(len(self.p_str)):
                self.style_signal.emit(1, 'background-color: rgb(0, 191, 255);')
                time.sleep(self.animation_widget.act_speed / 1000)
                self.style_signal.emit(1, '')
                if self.animation_widget.t_string[i+j] == self.animation_widget.p_string[j]:
                    self.style_signal.emit(2, 'background-color: rgb(0, 191, 255);')
                    self.arrow_style_signal.emit('green')
                    time.sleep(self.animation_widget.act_speed / 1000)
                    if j < len(self.p_str) - 1:
                        self.text_signal.emit('    指针位置字符相同，向右移动指针')
                        self.animation_widget.arrow_signal.emit(1)
                        time.sleep(self.animation_widget.act_speed / 1000 + 0.05)
                    self.style_signal.emit(2, '')
                else:
                    self.style_signal.emit(3, 'background-color: rgb(0, 191, 255);')
                    self.text_signal.emit('    指针位置字符不同! 退出内层循环, 指针移向P串首位')
                    self.arrow_style_signal.emit('red')
                    time.sleep(self.animation_widget.act_speed / 1000)
                    self.style_signal.emit(3, '')
                    flag = False
                    break
                self.text_move_cursor_signal.emit()
            if flag:
                self.text_signal.emit('    在指针对应位置找到T串中出现的第一个P串！')
                self.text_move_cursor_signal.emit()
                break
            else:
                if i < len(self.t_str) - len(self.p_str):
                    self.text_signal.emit('    向右移动P串！')
                    self.animation_widget.p_str_signal.emit(1)
                    time.sleep(self.animation_widget.act_speed / 1000 + 0.05)
                    self.animation_widget.arrow_signal.emit(0)
                    time.sleep(self.animation_widget.act_speed / 1000 + 0.05)
                else:
                    self.text_signal.emit('    未在T串中找到P串！')
                    self.text_move_cursor_signal.emit()
        self.animation_widget._no_act = True
        self.btn_enable_signal.emit(True)

    def start_match(self):
        self._stop_flag = False
        self.animation_widget._no_act = False
        thread = threading.Thread(target=self.matching, daemon=True)
        thread.start()
