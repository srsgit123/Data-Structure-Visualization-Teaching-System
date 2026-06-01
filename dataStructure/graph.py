from PyQt5.QtGui import QMouseEvent, QPainter, QPen, QCursor, QColor
from PyQt5.QtCore import Qt, QRectF, pyqtSignal, QPoint, QTimer
from PyQt5.QtWidgets import QApplication, QWidget, QPushButton, QHBoxLayout, QVBoxLayout, QMessageBox, QInputDialog, \
    QDialog, QLabel, QTableWidget, QTableWidgetItem, QLineEdit, QHeaderView

import sys
import threading
import time

class PushButton(QPushButton):
    long_pressed = pyqtSignal()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.timer = QTimer()
        self.timer.timeout.connect(self._long_pressed)
        self.is_moving = False

    def mousePressEvent(self, evt: QMouseEvent):
        super().mousePressEvent(evt)
        self.timer.start(200)
        self.is_moving = True
        self.setCursor(Qt.PointingHandCursor)

    def mouseReleaseEvent(self, evt: QMouseEvent):
        if self.timer.remainingTime() <= 0:
            self.blockSignals(True)
        self.timer.stop()
        self.is_moving = False
        self.setCursor(Qt.ArrowCursor)
        super().mouseReleaseEvent(evt)
        self.blockSignals(False)

    def mouseMoveEvent(self, e: QMouseEvent) -> None:
        if self.is_moving:
            self.move(self.pos().x() + e.pos().x() - 20, self.pos().y() + e.pos().y() - 20)
            self.parent().update()

    def _long_pressed(self):
        self.timer.stop()
        # noinspection PyUnresolvedReferences
        self.long_pressed.emit()


class GraphWindow(QWidget):
    add_node_finished = pyqtSignal()

    def __init__(self, parent=None):
        super(GraphWindow, self).__init__(parent)
        self.unused_nodes: list[int] = [i for i in range(0, 26)]
        self.adjacency_list = [[] for _ in range(26)]
        self.adjacency_matrix = [[None] * 26 for _ in range(26)]
        self.weight_matrix = [[None] * 26 for _ in range(26)]
        self.nodes = [None] * 26

        self.is_adding_node = False
        self.is_building_edge = False
        self.last_point = None
        self.new_point = None

        self.DEFAULT_NODE_COLOR = 'rgb(59, 143, 195)'
        self.FINISHED_COLOR = 'rgb(255, 165, 0)'
        self.DEFAULT_LINE_PEN = QPen(QColor(0, 0, 0), 2, Qt.SolidLine)
        self.FINISHED_LINE_PEN = QPen(QColor(153, 50, 204), 3, Qt.SolidLine)

    def paintEvent(self, a0) -> None:
        # 获取窗口
        main_rect = QRectF(3, 3, self.width() - 6, self.height() - 6)

        # 创建画笔
        paint = QPainter()
        paint.begin(self)

        # 填充背景
        paint.fillRect(main_rect, Qt.white)
        paint.setPen(QPen(Qt.gray, 1, Qt.SolidLine))
        paint.drawRect(main_rect)
        # 画边
        paint.setRenderHint(QPainter.Antialiasing)
        paint.setPen(self.DEFAULT_LINE_PEN)
        if self.is_building_edge:
            paint.drawLine(self.last_point[0], self.new_point)
        for i in range(26):
            for j in range(i + 1, 26):
                if self.adjacency_matrix[i][j] is not None:
                    paint.setPen(self.adjacency_matrix[i][j])
                    paint.drawLine(
                        self.nodes[i].geometry().center(),
                        self.nodes[j].geometry().center()
                    )
        
        # 绘制边的权重
        for i in range(26):
            for j in range(i + 1, 26):
                if self.weight_matrix[i][j] is not None:
                    center1 = self.nodes[i].geometry().center()
                    center2 = self.nodes[j].geometry().center()
                    mid_x = (center1.x() + center2.x()) / 2
                    mid_y = (center1.y() + center2.y()) / 2
                    
                    # 设置字体和颜色
                    paint.setPen(QPen(QColor(255, 0, 0), 2))
                    paint.setFont(paint.font())
                    # 绘制权重值
                    paint.drawText(int(mid_x) - 10, int(mid_y) + 5, str(self.weight_matrix[i][j]))

        # 消除画笔
        paint.end()

    def mousePressEvent(self, a0: QMouseEvent):
        if self.is_adding_node and a0.buttons() == Qt.LeftButton:
            self.is_adding_node = False
            self.add_node(a0.pos())
        elif self.is_building_edge and a0.buttons() == Qt.RightButton:
            self.is_building_edge = False
            self.update()

    def mouseMoveEvent(self, a0: QMouseEvent):
        self.new_point = a0.pos()
        self.update()

    def add_node(self, point: QPoint):
        if self.unused_nodes:
            name = self.unused_nodes.pop(0)
            node = self._build_node(name)
            node.move(point.x() - 20, point.y() - 20)
            node.show()
            node.clicked.connect(self.add_edge)
            self.nodes[name] = node
            self.add_node_finished.emit()
        else:
            QMessageBox.warning(self, '警告', '超出结点数量限制', QMessageBox.Ok)

    def _build_node(self, char):
        btn = PushButton(chr(char + 65), self)  # 创建可视化对象
        btn.resize(40, 40)
        btn.setStyleSheet(
            """
                QPushButton {
                    border-radius: 20px;
                    background-color: rgb(59, 143, 195);
                    color: white;
                    font: 24px;
                }
            """)
        return btn

    def add_edge(self):
        node = self.sender()
        if self.is_building_edge:
            self.is_building_edge = False
            self.setMouseTracking(False)
            if self.adjacency_matrix[self.last_point[1]][ord(node.text()) - 65] is not None:
                self.adjacency_matrix[self.last_point[1]][ord(node.text()) - 65] = None
                self.adjacency_matrix[ord(node.text()) - 65][self.last_point[1]] = None
                self.weight_matrix[self.last_point[1]][ord(node.text()) - 65] = None
                self.weight_matrix[ord(node.text()) - 65][self.last_point[1]] = None
                self.adjacency_list[self.last_point[1]].pop(
                    self.adjacency_list[self.last_point[1]].index(ord(node.text()) - 65)
                )
                self.adjacency_list[ord(node.text()) - 65].pop(
                    self.adjacency_list[ord(node.text()) - 65].index(self.last_point[1])
                )
                self.update()
            else:
                if ord(node.text()) - 65 == self.last_point[1]:
                    return
                self.adjacency_matrix[self.last_point[1]][ord(node.text()) - 65] = self.DEFAULT_LINE_PEN
                self.adjacency_matrix[ord(node.text()) - 65][self.last_point[1]] = self.DEFAULT_LINE_PEN
                self.weight_matrix[self.last_point[1]][ord(node.text()) - 65] = 1
                self.weight_matrix[ord(node.text()) - 65][self.last_point[1]] = 1
                self.adjacency_list[self.last_point[1]].append(ord(node.text()) - 65)
                self.adjacency_list[ord(node.text()) - 65].append(self.last_point[1])
                self.update()
        else:
            self.is_building_edge = True
            self.setMouseTracking(True)
            self.last_point = (node.pos() + QPoint(20, 20), ord(node.text()) - 65)

    def del_node(self, node_id):
        if self.nodes[node_id] is None:
            QMessageBox.critical(self, '错误', '没有该结点', QMessageBox.Ok)
            return
        else:
            self.adjacency_list[node_id].clear()
            for j in range(26):
                if self.adjacency_matrix[j][node_id] is not None:
                    self.adjacency_matrix[j][node_id] = None
                    self.adjacency_matrix[node_id][j] = None
                    self.weight_matrix[j][node_id] = None
                    self.weight_matrix[node_id][j] = None
                    self.adjacency_list[j].pop(self.adjacency_list[j].index(node_id))
            node = self.nodes[node_id]
            node.close()
            node.deleteLater()
            self.nodes[node_id] = None
            self.unused_nodes.append(node_id)
            self.unused_nodes.sort()
            self.update()

    def set_node_color(self, node_id, color_rgb: str):
        self.nodes[node_id].setStyleSheet(
            """
                QPushButton {
                    border-radius: 20px;
                    background-color: %s;
                    color: white;
                    font: 24px;
                }
            """ % color_rgb)

    def set_edge_color(self, node_id1, node_id2, color_pen: QPen):
        self.adjacency_matrix[node_id1][node_id2] = color_pen
        self.adjacency_matrix[node_id2][node_id1] = color_pen
        self.update()

    def reset_color(self):
        for i in self.nodes:
            if i is not None:
                i.setStyleSheet(
                    """
                        QPushButton {
                            border-radius: 20px;
                            background-color: rgb(59, 143, 195);
                            color: white;
                            font: 24px;
                        }
                    """)
        for i in range(26):
            for j in range(i + 1, 26):
                if self.adjacency_matrix[i][j] is not None:
                    self.adjacency_matrix[i][j] = self.DEFAULT_LINE_PEN
                    self.adjacency_matrix[j][i] = self.DEFAULT_LINE_PEN
        self.update()


class EdgeWeightDialog(QDialog):
    def __init__(self, parent, weight_matrix, node_list):
        super().__init__(parent)
        self.setWindowTitle('设置边权重')
        self.weight_matrix = weight_matrix
        self.node_list = node_list
        self.edits = {}
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        
        # 创建表格
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(['边', '权重'])
        
        # 收集所有边
        edges = []
        for i in range(26):
            for j in range(i + 1, 26):
                if self.weight_matrix[i][j] is not None:
                    edges.append((i, j))
        
        self.table.setRowCount(len(edges))
        
        for row, (i, j) in enumerate(edges):
            edge_str = f'{chr(i + 65)} - {chr(j + 65)}'
            self.table.setItem(row, 0, QTableWidgetItem(edge_str))
            
            edit = QLineEdit()
            edit.setText(str(self.weight_matrix[i][j]))
            self.table.setCellWidget(row, 1, edit)
            self.edits[(i, j)] = edit
        
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        # 按钮
        btn_layout = QHBoxLayout()
        self.btn_ok = QPushButton('确定')
        self.btn_cancel = QPushButton('取消')
        
        self.btn_ok.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        
        btn_layout.addWidget(self.btn_ok)
        btn_layout.addWidget(self.btn_cancel)
        
        layout.addWidget(self.table)
        layout.addLayout(btn_layout)
        self.setLayout(layout)
    
    def get_weights(self):
        weights = {}
        for (i, j), edit in self.edits.items():
            try:
                weight = int(edit.text())
                if weight <= 0:
                    QMessageBox.warning(self, '警告', '权重必须为正整数！')
                    return None
                weights[(i, j)] = weight
            except ValueError:
                QMessageBox.warning(self, '警告', '请输入有效的数字！')
                return None
        return weights


class MW(QWidget):
    set_node_color_signal = pyqtSignal(int, str)
    set_edge_color_signal = pyqtSignal(int, int, object)
    show_message_signal = pyqtSignal(str, str)

    def __init__(self):
        super(MW, self).__init__(None)
        self.resize(800, 800)

        # 数据
        self.speed = 0.6
        self._stop_flag = False

        # 主布局 （上控制，下图形)
        self.control = QHBoxLayout()  # 控制按钮布局
        self.window = GraphWindow()  # 图形区域
        # noinspection PyUnresolvedReferences
        self.window.add_node_finished.connect(self.new_node_finished)
        self.set_node_color_signal.connect(self.window.set_node_color)
        self.set_edge_color_signal.connect(self.window.set_edge_color)
        self.show_message_signal.connect(self.show_message_box)
        self.main_layout = QVBoxLayout()
        self.main_layout.addLayout(self.control)
        self.main_layout.addWidget(self.window)
        self.setLayout(self.main_layout)
        # region 控制按钮区域
        self.btn_new_node = QPushButton('添加结点')
        self.btn_del_node = QPushButton('删除结点')
        self.btn_reset = QPushButton('初始化')
        self.btn_set_speed = QPushButton('设置速度')
        self.btn_dfs_anim = QPushButton('深度优先遍历')
        self.btn_bfs_anim = QPushButton('广度优先遍历')
        self.btn_dijkstra_anim = QPushButton('最短路径(Dijkstra)')
        self.show_table_and_matrix = QPushButton('显示邻接表和邻接矩阵')
        # ========================================= #
        self.btn_new_node.clicked.connect(self._on_new_node_clicked)
        self.btn_del_node.clicked.connect(self._on_delete_node_clicked)
        self.btn_reset.clicked.connect(self._on_reset_clicked)
        self.btn_set_speed.clicked.connect(self._on_set_speed_clicked)
        self.btn_dfs_anim.clicked.connect(self._on_dfs_clicked)
        self.btn_bfs_anim.clicked.connect(self._on_bfs_clicked)
        self.btn_dijkstra_anim.clicked.connect(self._on_dijkstra_clicked)
        self.show_table_and_matrix.clicked.connect(self._on_show_table_and_matrix_clicked)
        # ========================================= #
        self.control.addWidget(self.btn_new_node)
        self.control.addStretch(1)
        self.control.addWidget(self.btn_del_node)
        self.control.addStretch(1)
        self.control.addWidget(self.btn_reset)
        self.control.addStretch(1)
        self.control.addWidget(self.btn_set_speed)
        self.control.addStretch(1)
        self.control.addWidget(self.btn_dfs_anim)
        self.control.addStretch(1)
        self.control.addWidget(self.btn_bfs_anim)
        self.control.addStretch(1)
        self.control.addWidget(self.btn_dijkstra_anim)
        self.control.addStretch(1)
        self.control.addWidget(self.show_table_and_matrix)
        # endregion

    def closeEvent(self, event):
        self._stop_flag = True
        event.accept()

    def show_message_box(self, title, message):
        QMessageBox.information(self, title, message)

    def _on_new_node_clicked(self):
        self.btn_new_node.setEnabled(False)
        self.window.is_adding_node = True
        self.window.setCursor(Qt.PointingHandCursor)

    def new_node_finished(self):
        self.btn_new_node.setEnabled(True)
        self.window.setCursor(Qt.ArrowCursor)

    def _on_delete_node_clicked(self):
        arr = []
        for i in range(26):
            if self.window.nodes[i] is not None:
                arr.append(chr(i + 65))
        if arr:
            ch, ok = QInputDialog.getItem(self, '删除结点', '选择要删除的结点', arr, len(arr) - 1, False)
            if ok:
                node_id = ord(ch) - 65
                self.window.del_node(node_id)
        else:
            QMessageBox.critical(self, '错误', '无结点！', QMessageBox.Ok)

    def _on_reset_clicked(self):
        self.window.reset_color()

    def _on_set_speed_clicked(self):
        num, ok = QInputDialog.getDouble(self, '设置演示速度', '单位：秒')
        if ok and num:
            self.speed = num

    def is_connected_graph(self):
        if len(self.window.unused_nodes) >= 26:
            QMessageBox.critical(self, '错误', '无结点！', QMessageBox.Ok)
            return False
        node_arr = {}
        node_nums = 0
        now_node = 0
        for i in range(26):
            if self.window.nodes[i] is not None:
                now_node = i
                break
        stack = []

        for i in range(26):
            if self.window.nodes[i] is not None:
                node_arr[i] = True
                node_nums += 1

        while node_nums > 0:
            if node_arr[now_node]:
                node_nums -= 1
                node_arr[now_node] = False

            for i in self.window.adjacency_list[now_node]:
                if node_arr[i]:
                    stack.append(now_node)
                    now_node = i
                    break
            else:
                if stack:
                    now_node = stack.pop()
                else:
                    return False
        return True

    def _get_start_node(self):
        arr = []
        for i in range(26):
            if self.window.nodes[i] is not None:
                arr.append(chr(i + 65))
        if arr:
            ch, ok = QInputDialog.getItem(self, '搜索', '选择开始结点', arr, 0, False)
            if ok:
                return ord(ch) - 65

    def _get_end_node(self):
        arr = []
        for i in range(26):
            if self.window.nodes[i] is not None:
                arr.append(chr(i + 65))
        if arr:
            ch, ok = QInputDialog.getItem(self, '最短路径', '选择目标结点', arr, 0, False)
            if ok:
                return ord(ch) - 65

    def _on_dfs_clicked(self):
        if self.is_connected_graph():
            self.window.reset_color()
            start_id = self._get_start_node()
            if start_id is None:
                pass
            else:
                self._stop_flag = False
                th = threading.Thread(target=self.dfs, args=(start_id,), daemon=True)
                th.start()
        else:
            QMessageBox.critical(self, '错误', '非连通图！', QMessageBox.Ok)

    def dfs(self, start_id):
        node_arr = {}
        node_nums = 0
        now_node = start_id
        stack = []

        for i in range(26):
            if self.window.nodes[i] is not None:
                node_arr[i] = True
                node_nums += 1

        while node_nums > 0 and not self._stop_flag:
            if node_arr[now_node]:
                node_nums -= 1
                self.set_node_color_signal.emit(now_node, self.window.FINISHED_COLOR)
                node_arr[now_node] = False
                time.sleep(self.speed)

            for i in self.window.adjacency_list[now_node]:
                if node_arr[i]:
                    self.set_edge_color_signal.emit(now_node, i, self.window.FINISHED_LINE_PEN)
                    time.sleep(self.speed)

                    stack.append(now_node)
                    now_node = i
                    break
            else:
                now_node = stack.pop()

    def _on_bfs_clicked(self):
        if self.is_connected_graph():
            self.window.reset_color()
            start_id = self._get_start_node()
            if start_id is None:
                pass
            else:
                self._stop_flag = False
                th = threading.Thread(target=self.bfs, args=(start_id,), daemon=True)
                th.start()
        else:
            QMessageBox.critical(self, '错误', '非连通图！', QMessageBox.Ok)

    def bfs(self, start_id):
        node_arr = {}
        node_nums = 0
        queue = []

        for i in range(26):
            if self.window.nodes[i] is not None:
                node_arr[i] = True
                node_nums += 1

        self.set_node_color_signal.emit(start_id, self.window.FINISHED_COLOR)
        time.sleep(self.speed)
        node_arr[start_id] = False
        for i in self.window.adjacency_list[start_id]:
            queue.append((i, start_id))
        while queue and not self._stop_flag:
            node = queue.pop(0)
            self.set_edge_color_signal.emit(node[1], node[0], self.window.FINISHED_LINE_PEN)
            time.sleep(self.speed)
            self.set_node_color_signal.emit(node[0], self.window.FINISHED_COLOR)
            time.sleep(self.speed)
            node_arr[node[0]] = False
            for i in self.window.adjacency_list[node[0]]:
                if node_arr[i]:
                    for j in queue:
                        if j[0] == i:
                            break
                    else:
                        queue.append((i, node[0]))

    def _on_dijkstra_clicked(self):
        if self.is_connected_graph():
            dlg = EdgeWeightDialog(self, self.window.weight_matrix, self.window.nodes)
            if dlg.exec_() == QDialog.Accepted:
                weights = dlg.get_weights()
                if weights is None:
                    return
                for (i, j), weight in weights.items():
                    self.window.weight_matrix[i][j] = weight
                    self.window.weight_matrix[j][i] = weight
                
                self.window.reset_color()
                start_id = self._get_start_node()
                if start_id is None:
                    return
                end_id = self._get_end_node()
                if end_id is None:
                    return
                if start_id == end_id:
                    QMessageBox.critical(self, '错误', '起点和终点不能相同！', QMessageBox.Ok)
                    return
                self._stop_flag = False
                th = threading.Thread(target=self.dijkstra, args=(start_id, end_id), daemon=True)
                th.start()
        else:
            QMessageBox.critical(self, '错误', '非连通图！', QMessageBox.Ok)

    def dijkstra(self, start_id, end_id):
        INF = float('inf')
        dist = [INF] * 26
        visited = [False] * 26
        prev = [-1] * 26

        dist[start_id] = 0
        node_arr = {}
        node_list = []
        
        for i in range(26):
            if self.window.nodes[i] is not None:
                node_arr[i] = True
                node_list.append(i)
        
        # 标记起点
        self.set_node_color_signal.emit(start_id, 'rgb(0, 255, 0)')
        time.sleep(self.speed)
        
        while not all(visited[i] for i in node_list) and not self._stop_flag:
            # 找到未访问的距离最小的结点
            min_dist = INF
            u = -1
            for i in node_list:
                if not visited[i] and dist[i] < min_dist:
                    min_dist = dist[i]
                    u = i
            
            if u == -1:
                break
            
            visited[u] = True
            
            # 标记当前访问的结点
            if u != start_id:
                self.set_node_color_signal.emit(u, 'rgb(255, 165, 0)')
                time.sleep(self.speed)
            
            if u == end_id:
                break
            
            for v in self.window.adjacency_list[u]:
                weight = self.window.weight_matrix[u][v]
                if not visited[v] and dist[v] > dist[u] + weight:
                    dist[v] = dist[u] + weight
                    prev[v] = u
                    self.set_edge_color_signal.emit(u, v, self.window.FINISHED_LINE_PEN)
                    time.sleep(self.speed)
        
        # 回溯路径并高亮显示
        path = []
        current = end_id
        while current != -1:
            path.append(current)
            current = prev[current]
        
        path.reverse()
        
        if len(path) > 1 and path[0] == start_id:
            # 计算总权重
            total_weight = 0
            for i in range(len(path) - 1):
                total_weight += self.window.weight_matrix[path[i]][path[i+1]]
            
            # 标记路径结点为绿色
            for node in path:
                self.set_node_color_signal.emit(node, 'rgb(0, 255, 0)')
                time.sleep(self.speed * 0.5)
            
            # 标记路径边为绿色
            green_pen = QPen(QColor(0, 255, 0), 3, Qt.SolidLine)
            for i in range(len(path) - 1):
                self.set_edge_color_signal.emit(path[i], path[i+1], green_pen)
                time.sleep(self.speed * 0.5)
        
            # 显示路径信息
            path_str = ' -> '.join([chr(n + 65) for n in path])
            self.show_message_signal.emit('最短路径', f'从 {chr(start_id + 65)} 到 {chr(end_id + 65)} 的最短路径：\n{path_str}\n路径总权重：{total_weight}')
        else:
            self.show_message_signal.emit('提示', '未找到路径！')

    def _on_show_table_and_matrix_clicked(self):
        dia = QDialog(self)
        dia.setWindowTitle('邻接表和邻接矩阵')
        dia.setLayout(QHBoxLayout())
        table_layout = QVBoxLayout()
        matrix_layout = QVBoxLayout()
        dia.layout().addLayout(table_layout)
        dia.layout().addLayout(matrix_layout)

        kk = []
        for i in range(26):
            if self.window.adjacency_list[i]:
                ss = [chr(x + 65) for x in self.window.adjacency_list[i]]
                text = chr(i + 65) + ' {' + ', '.join(ss) + '};'
                xx = QLabel(text)
                table_layout.addWidget(xx, 1, Qt.AlignLeft | Qt.AlignCenter)
                kk.append(i)
        text = ' 　│　' + '　'.join([chr(x + 65) for x in kk])
        matrix_layout.addWidget(QLabel(text), 1, Qt.AlignLeft | Qt.AlignCenter)
        text = ' ─┼─' + '─'.join(['─'] * len(kk))
        matrix_layout.addWidget(QLabel(text), 1, Qt.AlignLeft | Qt.AlignCenter)
        for i in kk:
            text = '%s　│　' % chr(i + 65)
            for j in kk:
                if self.window.adjacency_matrix[i][j] is None:
                    text += '0　'
                else:
                    text += '1　'
            matrix_layout.addWidget(QLabel(text), 1, Qt.AlignLeft | Qt.AlignCenter)
        dia.exec()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = MW()
    win.show()
    sys.exit(app.exec_())
