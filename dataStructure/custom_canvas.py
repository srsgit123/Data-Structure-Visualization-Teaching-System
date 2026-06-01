import json
import math
import random
from datetime import datetime

from PyQt5.QtCore import Qt, QPoint, QRectF, pyqtSignal
from PyQt5.QtGui import QPainter, QPen, QColor, QFont, QBrush
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QAction,
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from services.file_api import FileApiClient


class CanvasNode:
    def __init__(self, x, y, text='', color='#667eea', shape='circle'):
        self.x = x
        self.y = y
        self.radius = 30
        self.text = text
        self.color = color
        self._shape = shape
        self.id = id(self)
        self._update_size()
    
    @property
    def shape(self):
        return self._shape
    
    @shape.setter
    def shape(self, value):
        self._shape = value
        self._update_size()
    
    def _update_size(self):
        text_len = len(self.text)
        if self._shape == 'circle':
            self.width = 60
            self.height = 60
        else:
            base_width = 70
            text_width = max(0, text_len) * 14
            self.width = base_width + text_width
            self.height = 45
    
    def contains(self, point):
        if self.shape == 'circle':
            dx = point.x() - self.x
            dy = point.y() - self.y
            return math.sqrt(dx*dx + dy*dy) <= self.radius
        else:  # rectangle
            left = self.x - self.width // 2
            top = self.y - self.height // 2
            right = self.x + self.width // 2
            bottom = self.y + self.height // 2
            return left <= point.x() <= right and top <= point.y() <= bottom
    
    def to_dict(self):
        return {
            'x': self.x,
            'y': self.y,
            'text': self.text,
            'color': self.color,
            'shape': self.shape,
            'id': self.id,
            'width': self.width,
            'height': self.height
        }
    
    @classmethod
    def from_dict(cls, data):
        shape = data.get('shape', 'circle')
        node = cls(data['x'], data['y'], data['text'], data['color'], shape)
        node.id = data['id']
        node.width = data.get('width', node.width)
        node.height = data.get('height', node.height)
        return node


class CanvasEdge:
    def __init__(self, start_node, end_node, style='solid', has_arrow=True, has_double_arrow=False, color='#333333', text=''):
        self.start_node = start_node
        self.end_node = end_node
        self.style = style
        self.has_arrow = has_arrow
        self.has_double_arrow = has_double_arrow
        self.color = color
        self.text = text
    
    def to_dict(self, node_id_map):
        return {
            'start_id': node_id_map[self.start_node],
            'end_id': node_id_map[self.end_node],
            'style': self.style,
            'has_arrow': self.has_arrow,
            'has_double_arrow': self.has_double_arrow,
            'color': self.color,
            'text': self.text
        }
    
    @classmethod
    def from_dict(cls, data, node_map):
        start = node_map[data['start_id']]
        end = node_map[data['end_id']]
        return cls(start, end, data['style'], data['has_arrow'], 
                   data.get('has_double_arrow', False), data['color'], data.get('text', ''))


class CanvasContainer:
    def __init__(self, x, y, length=5, color='#ff4444', text=''):
        self.x = x
        self.y = y
        self.length = length
        self.width = 80
        self.item_height = 30
        self.color = color
        self.text = text
        self.id = id(self)
        self.items = []
        self.pop_sequence = []
    
    def contains(self, point):
        if isinstance(self, StackContainer):
            # 栈的点击检测
            left = self.x - self.width // 2
            top = self.y - (self.length * self.item_height) // 2
            right = self.x + self.width // 2
            bottom = self.y + (self.length * self.item_height) // 2
        elif isinstance(self, QueueContainer):
            # 队列的点击检测，使用实际绘制的高度
            left = self.x - (self.length * self.width) // 2
            queue_height = 70  # 与绘制时使用的高度一致
            top = self.y - queue_height // 2
            right = self.x + (self.length * self.width) // 2
            bottom = self.y + queue_height // 2
        else:
            # 默认检测逻辑
            left = self.x - self.width // 2
            top = self.y - (self.length * self.item_height) // 2
            right = self.x + self.width // 2
            bottom = self.y + (self.length * self.item_height) // 2
        return left <= point.x() <= right and top <= point.y() <= bottom
    
    def to_dict(self):
        return {
            'x': self.x,
            'y': self.y,
            'length': self.length,
            'color': self.color,
            'text': self.text,
            'id': self.id,
            'type': self.__class__.__name__,
            'items': self.items,
            'pop_sequence': self.pop_sequence
        }


class StackContainer(CanvasContainer):
    def __init__(self, x, y, length=5, color='#ff4444', text=''):
        super().__init__(x, y, length, color, text)
    
    def push(self, item):
        if len(self.items) < self.length:
            self.items.append(item)
            return True
        return False
    
    def pop(self):
        if self.items:
            item = self.items.pop()
            self.pop_sequence.append(item)
            return item
        return None
    
    def clear(self):
        self.items.clear()
    
    @classmethod
    def from_dict(cls, data):
        stack = cls(data['x'], data['y'], data['length'], data['color'], data.get('text', ''))
        stack.id = data['id']
        stack.items = data.get('items', [])
        stack.pop_sequence = data.get('pop_sequence', [])
        return stack


class QueueContainer(CanvasContainer):
    def __init__(self, x, y, length=5, color='#ff4444', text=''):
        super().__init__(x, y, length, color, text)
    
    def enqueue(self, item):
        if len(self.items) < self.length:
            self.items.append(item)
            return True
        return False
    
    def dequeue(self):
        if self.items:
            item = self.items.pop(0)
            self.pop_sequence.append(item)
            return item
        return None
    
    def clear(self):
        self.items.clear()
    
    @classmethod
    def from_dict(cls, data):
        queue = cls(data['x'], data['y'], data['length'], data['color'], data.get('text', ''))
        queue.id = data['id']
        queue.items = data.get('items', [])
        queue.pop_sequence = data.get('pop_sequence', [])
        return queue


class CustomCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.nodes = []
        self.edges = []
        self.containers = []
        self.selected_node = None
        self.selected_edge = None
        self.selected_container = None
        self.dragging = False
        self.drag_start_pos = QPoint()
        self.connecting = False
        self.connect_start_node = None
        self.temp_line_end = QPoint()
        self.current_color = '#667eea'
        self.current_line_style = 'solid'
        self.current_has_arrow = True
        self.current_has_double_arrow = False
        self.current_shape = 'circle'
        
        # 端点拖拽相关
        self.dragging_endpoint = False
        self.drag_edge = None
        self.is_start_endpoint = False
        
        # 容器拖拽相关
        self.dragging_container = False
        self.drag_start_container_pos = None
        
        # 容器边缘拖拽调整长度相关
        self.resizing_container = False
        self.resize_container = None
        self.resize_edge = None  # 'top', 'bottom', 'left', 'right'
        self.resize_start_pos = None
        self.resize_start_length = None
        
        # 操作历史记录
        self.undo_stack = []
        self.redo_stack = []
        self.history_limit = 50
        
        self.setMinimumSize(800, 600)
        self.setStyleSheet("""
            QWidget {
                background: #f8fafc;
                border: 2px solid #e2e8f0;
                border-radius: 8px;
            }
        """)
    
    def show_context_menu(self, pos):
        menu = QMenu(self)
        # 设置菜单样式，确保选中项可见
        menu.setStyleSheet("""
            QMenu {
                background-color: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                padding: 4px 0;
            }
            QMenu::item {
                padding: 8px 24px;
                background-color: transparent;
                color: #1e293b;
            }
            QMenu::item:selected {
                background-color: #667eea;
                color: white;
            }
            QMenu::item:disabled {
                color: #94a3b8;
            }
            QMenu::separator {
                height: 1px;
                background-color: #e2e8f0;
                margin: 4px 0;
            }
        """)
        
        # 根据选中的实体类型显示不同的菜单
        if self.selected_node:
            # 节点菜单
            edit_action = QAction('✏️ 编辑节点', self)
            edit_action.triggered.connect(lambda: self.edit_node(self.selected_node))
            menu.addAction(edit_action)
            
            delete_action = QAction('🗑️ 删除节点', self)
            delete_action.triggered.connect(self.delete_selected_node)
            menu.addAction(delete_action)
            
            menu.addSeparator()
            
            # 通用操作
            undo_action = QAction('↩️ 撤销', self)
            undo_action.setEnabled(len(self.undo_stack) > 0)
            undo_action.triggered.connect(self.undo)
            menu.addAction(undo_action)
            
            redo_action = QAction('↪️ 重做', self)
            redo_action.setEnabled(len(self.redo_stack) > 0)
            redo_action.triggered.connect(self.redo)
            menu.addAction(redo_action)
            
            menu.addSeparator()
            
            # 视图操作
            clear_action = QAction('🧹 清空画布', self)
            clear_action.triggered.connect(self.clear_all)
            menu.addAction(clear_action)
        
        elif self.selected_edge:
            # 连线菜单 - 只显示编辑和删除
            edit_action = QAction('✏️ 编辑连线', self)
            edit_action.triggered.connect(lambda: self.edit_edge(self.selected_edge))
            menu.addAction(edit_action)
            
            delete_action = QAction('🗑️ 删除连线', self)
            delete_action.triggered.connect(self.delete_selected_edge)
            menu.addAction(delete_action)
        
        elif self.selected_container:
            # 容器右键菜单
            delete_action = QAction('🗑️ 删除容器', self)
            delete_action.triggered.connect(self.delete_selected_container)
            menu.addAction(delete_action)
            
            menu.addSeparator()
            
            if isinstance(self.selected_container, StackContainer):
                # 栈操作菜单
                push_action = QAction('📥 入栈', self)
                push_action.triggered.connect(lambda: self.container_push(self.selected_container))
                push_action.setEnabled(len(self.selected_container.items) < self.selected_container.length)
                menu.addAction(push_action)
                
                pop_action = QAction('📤 出栈', self)
                pop_action.triggered.connect(lambda: self.container_pop(self.selected_container))
                pop_action.setEnabled(len(self.selected_container.items) > 0)
                menu.addAction(pop_action)
                
                menu.addSeparator()
                
                # 显示出栈序列
                if self.selected_container.pop_sequence:
                    seq_text = ' → '.join(map(str, self.selected_container.pop_sequence[:8]))
                    if len(self.selected_container.pop_sequence) > 8:
                        seq_text += ' → ...'
                    seq_action = QAction(f'📋 出栈序列: {seq_text}', self)
                    seq_action.setEnabled(False)
                    menu.addAction(seq_action)
                else:
                    seq_action = QAction('📋 出栈序列: (空)', self)
                    seq_action.setEnabled(False)
                    menu.addAction(seq_action)
                
            elif isinstance(self.selected_container, QueueContainer):
                # 队列操作菜单
                enqueue_action = QAction('📥 入队', self)
                enqueue_action.triggered.connect(lambda: self.container_enqueue(self.selected_container))
                enqueue_action.setEnabled(len(self.selected_container.items) < self.selected_container.length)
                menu.addAction(enqueue_action)
                
                dequeue_action = QAction('📤 出队', self)
                dequeue_action.triggered.connect(lambda: self.container_dequeue(self.selected_container))
                dequeue_action.setEnabled(len(self.selected_container.items) > 0)
                menu.addAction(dequeue_action)
                
                menu.addSeparator()
                
                # 显示出队序列
                if self.selected_container.pop_sequence:
                    seq_text = ' → '.join(map(str, self.selected_container.pop_sequence[:8]))
                    if len(self.selected_container.pop_sequence) > 8:
                        seq_text += ' → ...'
                    seq_action = QAction(f'📋 出队序列: {seq_text}', self)
                    seq_action.setEnabled(False)
                    menu.addAction(seq_action)
                else:
                    seq_action = QAction('📋 出队序列: (空)', self)
                    seq_action.setEnabled(False)
                    menu.addAction(seq_action)
            
            menu.addSeparator()
            
            # 通用操作
            clear_items_action = QAction('🧹 清空容器元素', self)
            clear_items_action.triggered.connect(lambda: self.clear_container_items(self.selected_container))
            clear_items_action.setEnabled(len(self.selected_container.items) > 0)
            menu.addAction(clear_items_action)
            
            clear_sequence_action = QAction('🔄 清空出序列', self)
            clear_sequence_action.triggered.connect(lambda: self.clear_container_pop_sequence(self.selected_container))
            clear_sequence_action.setEnabled(len(self.selected_container.pop_sequence) > 0)
            menu.addAction(clear_sequence_action)
        
        else:
            # 空白处菜单
            # 添加圆形节点
            add_circle_action = QAction('🔵 添加圆形节点', self)
            add_circle_action.triggered.connect(lambda: self.add_node_with_shape(pos.x(), pos.y(), 'circle'))
            menu.addAction(add_circle_action)
            
            # 添加矩形节点
            add_rect_action = QAction('⬜ 添加矩形节点', self)
            add_rect_action.triggered.connect(lambda: self.add_node_with_shape(pos.x(), pos.y(), 'rectangle'))
            menu.addAction(add_rect_action)
            
            menu.addSeparator()
            
            # 通用操作
            undo_action = QAction('↩️ 撤销', self)
            undo_action.setEnabled(len(self.undo_stack) > 0)
            undo_action.triggered.connect(self.undo)
            menu.addAction(undo_action)
            
            redo_action = QAction('↪️ 重做', self)
            redo_action.setEnabled(len(self.redo_stack) > 0)
            redo_action.triggered.connect(self.redo)
            menu.addAction(redo_action)
            
            menu.addSeparator()
            
            # 视图操作
            clear_action = QAction('🧹 清空画布', self)
            clear_action.triggered.connect(self.clear_all)
            menu.addAction(clear_action)
        
        menu.exec_(self.mapToGlobal(pos))
    
    def record_operation(self, op_type, data):
        self.undo_stack.append((op_type, data))
        if len(self.undo_stack) > self.history_limit:
            self.undo_stack.pop(0)
        self.redo_stack.clear()
    
    def undo(self):
        if not self.undo_stack:
            return
        
        op_type, data = self.undo_stack.pop()
        
        if op_type == 'add_node':
            if data['node'] in self.nodes:
                self.nodes.remove(data['node'])
                self.edges = [e for e in self.edges 
                             if e.start_node != data['node'] and e.end_node != data['node']]
        
        elif op_type == 'delete_node':
            self.nodes.append(data['node'])
            for edge in data['edges']:
                self.edges.append(edge)
        
        elif op_type == 'add_edge':
            if data['edge'] in self.edges:
                self.edges.remove(data['edge'])
        
        elif op_type == 'delete_edge':
            if data['edge'] not in self.edges:
                self.edges.append(data['edge'])
        
        elif op_type == 'edit_node':
            data['node'].text = data['old_text']
        
        elif op_type == 'edit_node_color':
            data['node'].color = data['old_color']
        
        elif op_type == 'edit_node_shape':
            data['node'].shape = data['old_shape']
        
        elif op_type == 'edit_edge':
            edge = data['edge']
            edge.text = data['old_state']['text']
            edge.style = data['old_state']['style']
            edge.has_arrow = data['old_state']['has_arrow']
            edge.has_double_arrow = data['old_state'].get('has_double_arrow', False)
        
        elif op_type == 'edit_edge_color':
            data['edge'].color = data['old_color']
        
        elif op_type == 'move_node':
            data['node'].x = data['old_pos'][0]
            data['node'].y = data['old_pos'][1]
        
        elif op_type == 'reconnect_edge':
            edge = data['edge']
            edge.start_node = data['old_start']
            edge.end_node = data['old_end']
        elif op_type == 'add_container':
            if data['container'] in self.containers:
                self.containers.remove(data['container'])
        elif op_type == 'delete_container':
            if data['container'] not in self.containers:
                self.containers.append(data['container'])
        elif op_type == 'move_container':
            container = data['container']
            container.x = data['old_pos'][0]
            container.y = data['old_pos'][1]
        elif op_type == 'edit_container':
            container = data['container']
            container.text = data['old_text']
        elif op_type == 'edit_container_length':
            container = data['container']
            container.length = data['old_length']
        elif op_type == 'edit_container_color':
            container = data['container']
            container.color = data['old_color']
        
        self.redo_stack.append((op_type, data))
        self.update()
    
    def redo(self):
        if not self.redo_stack:
            return
        
        op_type, data = self.redo_stack.pop()
        
        if op_type == 'add_node':
            if data['node'] not in self.nodes:
                self.nodes.append(data['node'])
        
        elif op_type == 'delete_node':
            if data['node'] in self.nodes:
                self.nodes.remove(data['node'])
                self.edges = [e for e in self.edges 
                             if e.start_node != data['node'] and e.end_node != data['node']]
        
        elif op_type == 'add_edge':
            if data['edge'] not in self.edges:
                self.edges.append(data['edge'])
        
        elif op_type == 'delete_edge':
            if data['edge'] in self.edges:
                self.edges.remove(data['edge'])
        
        elif op_type == 'edit_node':
            data['node'].text = data['new_text']
        
        elif op_type == 'edit_node_color':
            data['node'].color = data['new_color']
        
        elif op_type == 'edit_node_shape':
            data['node'].shape = data['new_shape']
        
        elif op_type == 'edit_edge':
            edge = data['edge']
            edge.text = data['new_state']['text']
            edge.style = data['new_state']['style']
            edge.has_arrow = data['new_state']['has_arrow']
            edge.has_double_arrow = data['new_state'].get('has_double_arrow', False)
        
        elif op_type == 'edit_edge_color':
            data['edge'].color = data['new_color']
        
        elif op_type == 'move_node':
            data['node'].x = data['new_pos'][0]
            data['node'].y = data['new_pos'][1]
        
        elif op_type == 'reconnect_edge':
            edge = data['edge']
            edge.start_node = data['new_start']
            edge.end_node = data['new_end']
        elif op_type == 'add_container':
            if data['container'] not in self.containers:
                self.containers.append(data['container'])
        elif op_type == 'delete_container':
            if data['container'] in self.containers:
                self.containers.remove(data['container'])
        elif op_type == 'move_container':
            container = data['container']
            container.x = data['new_pos'][0]
            container.y = data['new_pos'][1]
        elif op_type == 'edit_container':
            container = data['container']
            container.text = data['new_text']
        elif op_type == 'edit_container_length':
            container = data['container']
            container.length = data['new_length']
        elif op_type == 'edit_container_color':
            container = data['container']
            container.color = data['new_color']
        
        self.undo_stack.append((op_type, data))
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        self.draw_grid(painter)
        
        # 先绘制未选中的连线
        for edge in self.edges:
            if edge != self.selected_edge:
                self.draw_edge(painter, edge)
        
        # 绘制所有节点
        for node in self.nodes:
            self.draw_node(painter, node)
        
        # 绘制所有容器
        for container in self.containers:
            if container != self.selected_container:
                self.draw_container(painter, container)
        
        # 再绘制选中的连线（包括端点），确保在节点之上
        if self.selected_edge:
            self.draw_edge(painter, self.selected_edge)
        
        # 再绘制选中的容器，确保在节点和连线之上
        if self.selected_container:
            self.draw_container(painter, self.selected_container)
        
        # 绘制临时连线（包括端点拖拽时的临时效果），确保在最上层
        if self.connecting and self.connect_start_node:
            self.draw_temp_line(painter)
        # 绘制端点拖拽时的临时连线
        elif self.dragging_endpoint and self.drag_edge:
            self.draw_drag_temp_line(painter)
    
    def draw_grid(self, painter):
        pen = QPen(QColor('#e2e8f0'), 1, Qt.DotLine)
        painter.setPen(pen)
        grid_size = 40
        for x in range(0, self.width(), grid_size):
            painter.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), grid_size):
            painter.drawLine(0, y, self.width(), y)
    
    def draw_node(self, painter, node):
        color = QColor(node.color)
        
        brush = QBrush(color)
        painter.setBrush(brush)
        
        pen = QPen(QColor('#1e293b'), 2)
        if node == self.selected_node:
            pen = QPen(QColor('#ff6b6b'), 3)
        painter.setPen(pen)
        
        if node.shape == 'circle':
            # 绘制圆形节点
            painter.drawEllipse(QPoint(node.x, node.y), node.radius, node.radius)
            # 绘制文本
            painter.setPen(QColor('white'))
            font = QFont('Microsoft YaHei', 12, QFont.Bold)
            painter.setFont(font)
            painter.drawText(QRectF(node.x - node.radius, node.y - node.radius, 
                                     node.radius * 2, node.radius * 2), 
                             Qt.AlignCenter, node.text)
        else:  # rectangle
            # 绘制矩形节点
            left = node.x - node.width // 2
            top = node.y - node.height // 2
            painter.drawRect(left, top, node.width, node.height)
            # 绘制文本
            painter.setPen(QColor('white'))
            font = QFont('Microsoft YaHei', 12, QFont.Bold)
            painter.setFont(font)
            painter.drawText(QRectF(left, top, node.width, node.height), 
                             Qt.AlignCenter, node.text)
    
    def draw_edge(self, painter, edge):
        start = QPoint(edge.start_node.x, edge.start_node.y)
        end = QPoint(edge.end_node.x, edge.end_node.y)
        
        dx = end.x() - start.x()
        dy = end.y() - start.y()
        dist = math.sqrt(dx*dx + dy*dy)
        if dist == 0:
            return
        
        if edge.start_node.shape == 'circle':
            start_r = edge.start_node.radius
        else:
            angle = abs(math.atan2(dy, dx))
            if angle < math.pi / 4:
                start_r = edge.start_node.width // 2
            elif angle < math.pi * 3 / 4:
                start_r = edge.start_node.height // 2
            else:
                start_r = edge.start_node.width // 2
        
        if edge.end_node.shape == 'circle':
            end_r = edge.end_node.radius
        else:
            angle = abs(math.atan2(-dy, -dx))
            if angle < math.pi / 4:
                end_r = edge.end_node.width // 2
            elif angle < math.pi * 3 / 4:
                end_r = edge.end_node.height // 2
            else:
                end_r = edge.end_node.width // 2
        
        start_offset = QPoint(int(dx / dist * start_r), 
                              int(dy / dist * start_r))
        end_offset = QPoint(int(-dx / dist * end_r), 
                            int(-dy / dist * end_r))
        
        line_start = start + start_offset
        line_end = end + end_offset
        
        # 绘制线条
        color = QColor(edge.color)
        pen_width = 4 if edge == self.selected_edge else 2
        pen = QPen(color, pen_width)
        if edge.style == 'dashed':
            pen.setStyle(Qt.DashLine)
        elif edge.style == 'dotted':
            pen.setStyle(Qt.DotLine)
        painter.setPen(pen)
        
        painter.drawLine(line_start, line_end)
        
        if edge.has_double_arrow:
            self.draw_arrow(painter, line_end, line_start, color)
            self.draw_arrow(painter, line_start, line_end, color)
        elif edge.has_arrow:
            self.draw_arrow(painter, line_start, line_end, color)
        
        # 绘制文本
        if edge.text:
            mid_x = (line_start.x() + line_end.x()) // 2
            mid_y = (line_start.y() + line_end.y()) // 2 - 10
            
            painter.setPen(QColor('white'))
            painter.setBrush(QBrush(color))
            painter.drawRect(mid_x - 40, mid_y - 15, 80, 30)
            
            painter.setPen(QColor('white'))
            font = QFont('Microsoft YaHei', 10)
            painter.setFont(font)
            painter.drawText(mid_x - 40, mid_y - 15, 80, 30, Qt.AlignCenter, edge.text)
        
        # 如果是选中的连线，绘制端点
        if edge == self.selected_edge:
            # 绘制起点端点（在连线与节点的交点处）
            painter.setPen(QPen(Qt.red, 2))
            painter.setBrush(QBrush(Qt.yellow))
            painter.drawEllipse(line_start, 8, 8)
            
            # 绘制终点端点（在连线与节点的交点处）
            painter.setPen(QPen(Qt.red, 2))
            painter.setBrush(QBrush(Qt.yellow))
            painter.drawEllipse(line_end, 8, 8)
    
    def draw_arrow(self, painter, start, end, color):
        angle = math.atan2(end.y() - start.y(), end.x() - start.x())
        arrow_size = 15
        
        p1 = QPoint(
            int(end.x() - arrow_size * math.cos(angle - math.pi/6)),
            int(end.y() - arrow_size * math.sin(angle - math.pi/6))
        )
        p2 = QPoint(
            int(end.x() - arrow_size * math.cos(angle + math.pi/6)),
            int(end.y() - arrow_size * math.sin(angle + math.pi/6))
        )
        
        painter.setBrush(QBrush(color))
        painter.setPen(QPen(color, 2))
        painter.drawPolygon([end, p1, p2])
    
    def draw_container(self, painter, container):
        color = QColor(container.color)
        pen_width = 3 if container == self.selected_container else 2
        pen = QPen(color, pen_width)
        painter.setPen(pen)
        
        if isinstance(container, StackContainer):
            # 绘制栈 - 垂直结构
            left = container.x - container.width // 2
            top = container.y - (container.length * container.item_height) // 2
            right = container.x + container.width // 2
            bottom = container.y + (container.length * container.item_height) // 2
            
            # 绘制垂直栈结构
            painter.drawLine(left, top, left, bottom)
            painter.drawLine(left, bottom, right, bottom)
            painter.drawLine(right, top, right, bottom)
            
            # 绘制栈中元素
            item_height = container.item_height
            for i, item in enumerate(container.items):
                # 从栈底（下方）开始绘制
                item_top = bottom - (i + 1) * item_height + 2
                item_bottom = bottom - i * item_height - 2
                
                # 绘制元素背景
                fill_color = QColor(container.color)
                fill_color.setAlpha(80)
                painter.fillRect(left + 3, item_top, right - left - 6, item_bottom - item_top, fill_color)
                
                # 绘制元素文字
                painter.setPen(QPen(QColor('#333'), 2))
                font = QFont()
                font.setPixelSize(12)
                painter.setFont(font)
                painter.drawText(left, item_top, right - left, item_bottom - item_top, 
                                 Qt.AlignCenter, str(item))
                
                painter.setPen(pen)
            
            # 绘制栈顶指示
            if container.items:
                font = QFont()
                font.setPixelSize(10)
                painter.setFont(font)
                painter.setPen(QPen(QColor('#666'), 1))
                painter.drawText(right + 5, bottom - len(container.items) * item_height + 10, '栈顶↑')
            
        elif isinstance(container, QueueContainer):
            # 绘制队列 - 水平结构
            left = container.x - (container.length * container.width) // 2
            # 增加队列两条线之间的距离，使其能够容纳节点
            queue_height = 70  # 足够容纳一个节点
            top = container.y - queue_height // 2
            right = container.x + (container.length * container.width) // 2
            bottom = container.y + queue_height // 2
            
            # 绘制水平队列结构
            painter.drawLine(left, top, right, top)
            painter.drawLine(left, bottom, right, bottom)
            
            # 绘制队列中元素
            item_width = container.width
            for i, item in enumerate(container.items):
                # 从队头（左侧）开始绘制
                item_left = left + i * item_width + 3
                item_right = left + (i + 1) * item_width - 3
                
                # 绘制元素背景
                fill_color = QColor(container.color)
                fill_color.setAlpha(80)
                painter.fillRect(item_left, top + 3, item_right - item_left, queue_height - 6, fill_color)
                
                # 绘制元素文字
                painter.setPen(QPen(QColor('#333'), 2))
                font = QFont()
                font.setPixelSize(12)
                painter.setFont(font)
                painter.drawText(item_left, top + 3, item_right - item_left, queue_height - 6, 
                                 Qt.AlignCenter, str(item))
                
                painter.setPen(pen)
            
            # 绘制队头队尾指示
            if container.items:
                font = QFont()
                font.setPixelSize(10)
                painter.setFont(font)
                painter.setPen(QPen(QColor('#666'), 1))
                painter.drawText(left + 5, top - 5, '队头→')
                painter.drawText(right - 40, bottom + 15, '←队尾')
    
    def draw_temp_line(self, painter):
        start = QPoint(self.connect_start_node.x, self.connect_start_node.y)
        pen = QPen(QColor('#667eea'), 2, Qt.DashLine)
        painter.setPen(pen)
        painter.drawLine(start, self.temp_line_end)
    
    def draw_drag_temp_line(self, painter):
        if self.drag_edge:
            # 确定临时连线的起点和终点
            if self.is_start_endpoint:
                # 拖拽起点端点
                end_node = self.drag_edge.end_node
                end = QPoint(end_node.x, end_node.y)
                # 计算终点偏移
                dx = end.x() - self.temp_line_end.x()
                dy = end.y() - self.temp_line_end.y()
                dist = math.sqrt(dx*dx + dy*dy)
                if dist > 0:
                    end_offset = QPoint(int(-dx / dist * end_node.radius), 
                                        int(-dy / dist * end_node.radius))
                    line_end = end + end_offset
                else:
                    line_end = end
                # 绘制从当前鼠标位置到终点的临时连线
                pen = QPen(QColor('#ff6b6b'), 2, Qt.DashLine)
                painter.setPen(pen)
                painter.drawLine(self.temp_line_end, line_end)
                # 绘制箭头
                self.draw_arrow(painter, self.temp_line_end, line_end, QColor('#ff6b6b'))
            else:
                # 拖拽终点端点
                start_node = self.drag_edge.start_node
                start = QPoint(start_node.x, start_node.y)
                # 计算起点偏移
                dx = self.temp_line_end.x() - start.x()
                dy = self.temp_line_end.y() - start.y()
                dist = math.sqrt(dx*dx + dy*dy)
                if dist > 0:
                    start_offset = QPoint(int(dx / dist * start_node.radius), 
                                         int(dy / dist * start_node.radius))
                    line_start = start + start_offset
                else:
                    line_start = start
                # 绘制从起点到当前鼠标位置的临时连线
                pen = QPen(QColor('#ff6b6b'), 2, Qt.DashLine)
                painter.setPen(pen)
                painter.drawLine(line_start, self.temp_line_end)
                # 绘制箭头
                self.draw_arrow(painter, line_start, self.temp_line_end, QColor('#ff6b6b'))
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            pos = event.pos()
            
            # 首先检查是否点击了节点 - 优先级最高
            for node in reversed(self.nodes):
                if node.contains(pos):
                    self.selected_node = node
                    self.selected_edge = None
                    self.dragging = True
                    self.drag_start_pos = pos - QPoint(node.x, node.y)
                    # 记录拖拽开始时的节点位置
                    self.drag_start_node_pos = (node.x, node.y)
                    self.update()
                    return
            
            # 检查是否点击了任何连线的端点
            for edge in reversed(self.edges):
                if self.is_endpoint(pos, edge, True):
                    self.selected_edge = edge
                    self.selected_node = None
                    self.dragging_endpoint = True
                    self.drag_edge = edge
                    self.is_start_endpoint = True
                    self.drag_start_pos = pos
                    self.update()
                    return
                if self.is_endpoint(pos, edge, False):
                    self.selected_edge = edge
                    self.selected_node = None
                    self.dragging_endpoint = True
                    self.drag_edge = edge
                    self.is_start_endpoint = False
                    self.drag_start_pos = pos
                    self.update()
                    return
            
            # 检查是否点击了连线
            for edge in reversed(self.edges):
                if self.edge_contains(edge, pos):
                    self.selected_edge = edge
                    self.selected_node = None
                    self.update()
                    return
            
            # 检查是否点击了容器边缘
            for container in reversed(self.containers):
                edge = self.get_container_edge(pos, container)
                if edge:
                    self.selected_container = container
                    self.selected_node = None
                    self.selected_edge = None
                    self.resizing_container = True
                    self.resize_container = container
                    self.resize_edge = edge
                    self.resize_start_pos = pos
                    self.resize_start_length = container.length
                    self.update()
                    return
            
            # 检查是否点击了容器
            for container in reversed(self.containers):
                if container.contains(pos):
                    self.selected_container = container
                    self.selected_node = None
                    self.selected_edge = None
                    self.dragging_container = True
                    self.drag_start_pos = pos - QPoint(container.x, container.y)
                    self.drag_start_container_pos = (container.x, container.y)
                    self.update()
                    return
            
            # 点击空白处，取消所有选中
            self.selected_node = None
            self.selected_edge = None
            self.selected_container = None
            self.update()
        
        elif event.button() == Qt.RightButton:
            pos = event.pos()
            
            # 检查是否点击了节点 - 进入连接模式
            for node in self.nodes:
                if node.contains(pos):
                    self.connecting = True
                    self.connect_start_node = node
                    self.temp_line_end = pos
                    self.update()
                    return
            
            # 检查是否点击了连线 - 显示菜单
            for edge in self.edges:
                if self.edge_contains(edge, pos):
                    self.selected_edge = edge
                    self.selected_node = None
                    self.show_context_menu(pos)
                    return
            
            # 点击空白处 - 显示菜单
            self.selected_node = None
            self.selected_edge = None
            self.show_context_menu(pos)
    
    def mouseMoveEvent(self, event):
        pos = event.pos()
        
        # 检查鼠标是否悬停在容器边缘，显示相应的光标
        if not self.resizing_container and not self.dragging_container:
            cursor_changed = False
            # 遍历所有容器，检查鼠标是否在任何容器的边缘
            for container in reversed(self.containers):
                edge = self.get_container_edge(pos, container)
                if edge:
                    # 根据边缘设置相应的光标
                    if edge in ['top', 'bottom']:
                        self.setCursor(Qt.SizeVerCursor)
                    elif edge in ['left', 'right']:
                        self.setCursor(Qt.SizeHorCursor)
                    cursor_changed = True
                    break
            if not cursor_changed:
                self.setCursor(Qt.ArrowCursor)
        
        if self.dragging_endpoint and self.drag_edge:
            # 端点拖拽时，绘制临时效果
            self.temp_line_end = pos
            self.update()
        elif self.dragging and self.selected_node:
            # 拖拽过程中不记录操作历史，只更新位置
            self.selected_node.x = pos.x() - self.drag_start_pos.x()
            self.selected_node.y = pos.y() - self.drag_start_pos.y()
            self.update()
        elif self.dragging_container and self.selected_container:
            # 拖拽容器
            self.selected_container.x = pos.x() - self.drag_start_pos.x()
            self.selected_container.y = pos.y() - self.drag_start_pos.y()
            self.update()
        elif self.resizing_container and self.resize_container:
            # 调整容器长度
            if isinstance(self.resize_container, StackContainer):
                # 栈的长度调整
                if self.resize_edge == 'top':
                    # 向上拖动减小长度
                    delta = (pos.y() - self.resize_start_pos.y()) // 30
                    new_length = max(1, self.resize_start_length - delta)
                elif self.resize_edge == 'bottom':
                    # 向下拖动增加长度
                    delta = (pos.y() - self.resize_start_pos.y()) // 30
                    new_length = max(1, self.resize_start_length + delta)
                else:
                    new_length = self.resize_start_length
            elif isinstance(self.resize_container, QueueContainer):
                # 队列的长度调整
                if self.resize_edge == 'left':
                    # 向左拖动减小长度
                    delta = (self.resize_start_pos.x() - pos.x()) // 80
                    new_length = max(1, self.resize_start_length + delta)
                elif self.resize_edge == 'right':
                    # 向右拖动增加长度
                    delta = (pos.x() - self.resize_start_pos.x()) // 80
                    new_length = max(1, self.resize_start_length + delta)
                else:
                    new_length = self.resize_start_length
            
            # 更新容器长度
            if new_length != self.resize_container.length:
                self.resize_container.length = new_length
                self.update()
        
        if self.connecting:
            self.temp_line_end = pos
            self.update()
    
    def is_endpoint(self, pos, edge, is_start):
        """检查是否点击了连线的端点"""
        node = edge.start_node if is_start else edge.end_node
        other_node = edge.end_node if is_start else edge.start_node
        
        # 计算连线方向
        dx = other_node.x - node.x
        dy = other_node.y - node.y
        dist = math.sqrt(dx*dx + dy*dy)
        
        if dist == 0:
            # 自环情况，检查节点圆心
            endpoint_x = node.x
            endpoint_y = node.y
        else:
            # 计算端点位置（在节点边缘上）
            endpoint_x = node.x + (dx / dist) * node.radius
            endpoint_y = node.y + (dy / dist) * node.radius
        
        # 检查点击位置是否在端点附近
        mouse_dx = pos.x() - endpoint_x
        mouse_dy = pos.y() - endpoint_y
        return math.sqrt(mouse_dx*mouse_dx + mouse_dy*mouse_dy) <= 12
    
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.dragging_endpoint and self.drag_edge:
                # 处理端点拖拽结束
                pos = event.pos()
                new_node = None
                
                # 检查是否拖拽到了另一个节点
                for node in self.nodes:
                    if node.contains(pos):
                        new_node = node
                        break
                
                if new_node:
                    # 记录原始状态
                    old_start = self.drag_edge.start_node
                    old_end = self.drag_edge.end_node
                    
                    # 更新连线
                    if self.is_start_endpoint:
                        if new_node != old_end:  # 避免自环
                            self.drag_edge.start_node = new_node
                    else:
                        if new_node != old_start:  # 避免自环
                            self.drag_edge.end_node = new_node
                    
                    # 记录操作
                    if hasattr(self, 'record_operation'):
                        self.record_operation('reconnect_edge', {
                            'edge': self.drag_edge,
                            'old_start': old_start,
                            'old_end': old_end,
                            'new_start': self.drag_edge.start_node,
                            'new_end': self.drag_edge.end_node
                        })
                
                self.dragging_endpoint = False
                self.drag_edge = None
                self.temp_line_end = QPoint()
                self.update()
            else:
                # 拖拽结束时记录一次操作历史
                if self.dragging and self.selected_node:
                    old_pos = self.drag_start_node_pos
                    new_pos = (self.selected_node.x, self.selected_node.y)
                    if hasattr(self, 'record_operation') and old_pos != new_pos:
                        self.record_operation('move_node', {
                            'node': self.selected_node,
                            'old_pos': old_pos,
                            'new_pos': new_pos
                        })
                elif self.dragging_container and self.selected_container:
                    old_pos = self.drag_start_container_pos
                    new_pos = (self.selected_container.x, self.selected_container.y)
                    if hasattr(self, 'record_operation') and old_pos != new_pos:
                        self.record_operation('move_container', {
                            'container': self.selected_container,
                            'old_pos': old_pos,
                            'new_pos': new_pos
                        })
                elif self.resizing_container and self.resize_container:
                    old_length = self.resize_start_length
                    new_length = self.resize_container.length
                    if hasattr(self, 'record_operation') and old_length != new_length:
                        self.record_operation('edit_container_length', {
                            'container': self.resize_container,
                            'old_length': old_length,
                            'new_length': new_length
                        })
                self.dragging = False
                self.dragging_container = False
                self.resizing_container = False
                self.resize_container = None
                self.resize_edge = None
        
        elif event.button() == Qt.RightButton and self.connecting:
            pos = event.pos()
            for node in self.nodes:
                if node.contains(pos) and node != self.connect_start_node:
                    exists = any(
                        (e.start_node == self.connect_start_node and e.end_node == node) or
                        (e.start_node == node and e.end_node == self.connect_start_node)
                        for e in self.edges
                    )
                    if not exists:
                        edge = CanvasEdge(
                            self.connect_start_node, 
                            node, 
                            self.current_line_style,
                            self.current_has_arrow,
                            self.current_has_double_arrow,
                            self.current_color
                        )
                        self.edges.append(edge)
                        if hasattr(self, 'record_operation'):
                            self.record_operation('add_edge', {'edge': edge})
            self.connecting = False
            self.connect_start_node = None
            self.update()
    
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            pos = event.pos()
            for node in self.nodes:
                if node.contains(pos):
                    self.edit_node(node)
                    return
            # 检查是否双击了连线
            for edge in self.edges:
                if self.edge_contains(edge, pos):
                    self.edit_edge(edge)
                    return
    
    def edge_contains(self, edge, point):
        start = QPoint(edge.start_node.x, edge.start_node.y)
        end = QPoint(edge.end_node.x, edge.end_node.y)
        
        dx = end.x() - start.x()
        dy = end.y() - start.y()
        dist = math.sqrt(dx*dx + dy*dy)
        if dist == 0:
            return False
        
        start_offset = QPoint(int(dx / dist * edge.start_node.radius), 
                              int(dy / dist * edge.start_node.radius))
        end_offset = QPoint(int(-dx / dist * edge.end_node.radius), 
                            int(-dy / dist * edge.end_node.radius))
        
        line_start = start + start_offset
        line_end = end + end_offset
        
        closest_point = self.closest_point_on_line(line_start, line_end, point)
        distance = math.sqrt(
            (closest_point.x() - point.x())**2 + 
            (closest_point.y() - point.y())**2
        )
        return distance <= 4
    
    def closest_point_on_line(self, line_start, line_end, point):
        dx = line_end.x() - line_start.x()
        dy = line_end.y() - line_start.y()
        if dx == 0 and dy == 0:
            return line_start
        
        t = (((point.x() - line_start.x()) * dx + 
              (point.y() - line_start.y()) * dy) / 
             (dx*dx + dy*dy))
        t = max(0, min(1, t))
        
        x = line_start.x() + t * dx
        y = line_start.y() + t * dy
        return QPoint(int(x), int(y))
    
    def get_container_edge(self, pos, container):
        """检测鼠标是否悬停在容器的边缘"""
        if isinstance(container, StackContainer):
            # 栈的边缘检测
            left = container.x - container.width // 2
            top = container.y - (container.length * container.item_height) // 2
            right = container.x + container.width // 2
            bottom = container.y + (container.length * container.item_height) // 2
            
            # 检测边缘
            edge_threshold = 10
            if abs(pos.y() - top) <= edge_threshold and left <= pos.x() <= right:
                return 'top'
            elif abs(pos.y() - bottom) <= edge_threshold and left <= pos.x() <= right:
                return 'bottom'
        elif isinstance(container, QueueContainer):
            # 队列的边缘检测
            left = container.x - (container.length * container.width) // 2
            queue_height = 70
            top = container.y - queue_height // 2
            right = container.x + (container.length * container.width) // 2
            bottom = container.y + queue_height // 2
            
            # 检测边缘
            edge_threshold = 10
            if abs(pos.x() - left) <= edge_threshold and top <= pos.y() <= bottom:
                return 'left'
            elif abs(pos.x() - right) <= edge_threshold and top <= pos.y() <= bottom:
                return 'right'
        return None
    
    def edit_node(self, node):
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QPushButton, QLineEdit, QComboBox, QLabel
        
        dialog = QDialog(self)
        dialog.setWindowTitle('编辑节点')
        dialog.resize(300, 250)
        
        layout = QVBoxLayout()
        
        text_label = QLabel('节点文本:')
        layout.addWidget(text_label)
        text_edit = QLineEdit(node.text)
        layout.addWidget(text_edit)
        
        # 添加形状选择
        shape_label = QLabel('节点形状:')
        layout.addWidget(shape_label)
        shape_combo = QComboBox()
        shape_combo.addItems(['圆形', '矩形'])
        shapes = ['circle', 'rectangle']
        if node.shape in shapes:
            shape_combo.setCurrentIndex(shapes.index(node.shape))
        # 设置下拉菜单样式
        shape_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #e2e8f0;
                border-radius: 4px;
                padding: 8px;
                background-color: white;
                color: #1e293b;
            }
            QComboBox:hover {
                border-color: #667eea;
            }
            QComboBox:editable {
                background-color: white;
            }
            QComboBox QAbstractItemView {
                border: 1px solid #e2e8f0;
                border-radius: 4px;
                background-color: white;
                selection-background-color: #667eea;
                selection-color: white;
            }
            QComboBox QAbstractItemView::item {
                padding: 8px 16px;
                color: #1e293b;
            }
            QComboBox QAbstractItemView::item:hover {
                background-color: #f1f5f9;
                color: #1e293b;
            }
        """)
        layout.addWidget(shape_combo)
        
        # 自定义颜色显示区域
        color_label = QLabel('自定义颜色:')
        layout.addWidget(color_label)
        
        custom_color_grid = QGridLayout()
        custom_color_grid.setSpacing(5)
        custom_color_grid.setContentsMargins(0, 0, 0, 0)
        
        row = 0
        col = 0
        
        # 默认颜色列表
        default_colors = [
            '#667eea', '#764ba2', '#f093fb', '#4facfe', '#43e97b',
            '#fa709a', '#fee140', '#00f2fe', '#92fe9d', '#fecdd3'
        ]
        
        try:
            from PyQt5.QtGui import QColorDialog
            
            # 获取用户在颜色盘里设置的自定义颜色
            custom_color_count = QColorDialog.customCount()
            
            if custom_color_count > 0:
                # 使用用户的自定义颜色
                for i in range(custom_color_count):
                    try:
                        color = QColorDialog.customColor(i)
                        if color.isValid():
                            btn = QPushButton()
                            btn.setFixedSize(35, 35)
                            btn.setStyleSheet(f"background-color: {color.name()}; border-radius: 4px; border: 2px solid #e2e8f0;")
                            btn.clicked.connect(lambda checked, c=color.name(), n=node: self.set_node_color_direct(n, c))
                            custom_color_grid.addWidget(btn, row, col)
                            col += 1
                            if col >= 5:
                                col = 0
                                row += 1
                    except:
                        # 如果获取自定义颜色失败，使用默认颜色
                        break
                
                # 如果没有成功加载任何自定义颜色，使用默认颜色
                if row == 0 and col == 0:
                    for color in default_colors:
                        btn = QPushButton()
                        btn.setFixedSize(35, 35)
                        btn.setStyleSheet(f"background-color: {color}; border-radius: 4px; border: 2px solid #e2e8f0;")
                        btn.clicked.connect(lambda checked, c=color, n=node: self.set_node_color_direct(n, c))
                        custom_color_grid.addWidget(btn, row, col)
                        col += 1
                        if col >= 5:
                            col = 0
                            row += 1
            else:
                # 如果没有自定义颜色，使用默认颜色
                for color in default_colors:
                    btn = QPushButton()
                    btn.setFixedSize(35, 35)
                    btn.setStyleSheet(f"background-color: {color}; border-radius: 4px; border: 2px solid #e2e8f0;")
                    btn.clicked.connect(lambda checked, c=color, n=node: self.set_node_color_direct(n, c))
                    custom_color_grid.addWidget(btn, row, col)
                    col += 1
                    if col >= 5:
                        col = 0
                        row += 1
        except:
            # 如果QColorDialog相关操作失败，使用默认颜色
            for color in default_colors:
                btn = QPushButton()
                btn.setFixedSize(35, 35)
                btn.setStyleSheet(f"background-color: {color}; border-radius: 4px; border: 2px solid #e2e8f0;")
                btn.clicked.connect(lambda checked, c=color, n=node: self.set_node_color_direct(n, c))
                custom_color_grid.addWidget(btn, row, col)
                col += 1
                if col >= 5:
                    col = 0
                    row += 1
        
        layout.addLayout(custom_color_grid)
        
        # 更多颜色按钮
        more_color_btn = QPushButton('🎨 更多颜色')
        more_color_btn.clicked.connect(lambda: self.choose_node_color(node))
        more_color_btn.setStyleSheet("""
            QPushButton {
                background: #667eea;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
        """)
        layout.addWidget(more_color_btn)
        
        button_layout = QHBoxLayout()
        ok_btn = QPushButton('确定')
        delete_btn = QPushButton('删除节点')
        cancel_btn = QPushButton('取消')
        
        def ok_clicked():
            old_text = node.text
            old_shape = node.shape
            node.text = text_edit.text()
            node.shape = shapes[shape_combo.currentIndex()]
            
            if hasattr(self, 'record_operation'):
                if old_text != node.text:
                    self.record_operation('edit_node', {
                        'node': node, 
                        'old_text': old_text, 
                        'new_text': node.text
                    })
                if old_shape != node.shape:
                    self.record_operation('edit_node_shape', {
                        'node': node, 
                        'old_shape': old_shape, 
                        'new_shape': node.shape
                    })
            self.update()
            dialog.accept()
        
        def delete_clicked():
            # 直接删除节点，不需要确认
            # 记录要删除的节点和相关边
            removed_edges = [e for e in self.edges 
                          if e.start_node == node or e.end_node == node]
            deleted_node = node
            
            self.record_operation('delete_node', {
                'node': deleted_node,
                'edges': removed_edges
            })
            
            self.edges = [e for e in self.edges 
                         if e.start_node != node and e.end_node != node]
            self.nodes.remove(node)
            if self.selected_node == node:
                self.selected_node = None
            self.update()
            dialog.accept()
        
        ok_btn.clicked.connect(ok_clicked)
        delete_btn.clicked.connect(delete_clicked)
        cancel_btn.clicked.connect(dialog.reject)
        
        button_layout.addWidget(ok_btn)
        button_layout.addWidget(delete_btn)
        button_layout.addWidget(cancel_btn)
        layout.addLayout(button_layout)
        
        dialog.setLayout(layout)
        dialog.exec_()
    
    def edit_edge(self, edge):
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QPushButton, QLineEdit, QComboBox, QCheckBox
        
        dialog = QDialog(self)
        dialog.setWindowTitle('编辑连线')
        dialog.resize(350, 300)
        
        layout = QVBoxLayout()
        
        text_label = QLabel('连线文本:')
        layout.addWidget(text_label)
        text_edit = QLineEdit(edge.text)
        layout.addWidget(text_edit)
        
        # 自定义颜色显示区域
        color_label = QLabel('自定义颜色:')
        layout.addWidget(color_label)
        
        custom_color_grid = QGridLayout()
        custom_color_grid.setSpacing(5)
        custom_color_grid.setContentsMargins(0, 0, 0, 0)
        
        row = 0
        col = 0
        
        # 默认颜色列表
        default_colors = [
            '#667eea', '#764ba2', '#f093fb', '#4facfe', '#43e97b',
            '#fa709a', '#fee140', '#00f2fe', '#92fe9d', '#fecdd3'
        ]
        
        try:
            from PyQt5.QtGui import QColorDialog
            
            # 获取用户在颜色盘里设置的自定义颜色
            custom_color_count = QColorDialog.customCount()
            
            if custom_color_count > 0:
                # 使用用户的自定义颜色
                for i in range(custom_color_count):
                    try:
                        color = QColorDialog.customColor(i)
                        if color.isValid():
                            btn = QPushButton()
                            btn.setFixedSize(35, 35)
                            btn.setStyleSheet(f"background-color: {color.name()}; border-radius: 4px; border: 2px solid #e2e8f0;")
                            btn.clicked.connect(lambda checked, c=color.name(), e=edge: self.set_edge_color_direct(e, c))
                            custom_color_grid.addWidget(btn, row, col)
                            col += 1
                            if col >= 5:
                                col = 0
                                row += 1
                    except:
                        # 如果获取自定义颜色失败，使用默认颜色
                        break
                
                # 如果没有成功加载任何自定义颜色，使用默认颜色
                if row == 0 and col == 0:
                    for color in default_colors:
                        btn = QPushButton()
                        btn.setFixedSize(35, 35)
                        btn.setStyleSheet(f"background-color: {color}; border-radius: 4px; border: 2px solid #e2e8f0;")
                        btn.clicked.connect(lambda checked, c=color, e=edge: self.set_edge_color_direct(e, c))
                        custom_color_grid.addWidget(btn, row, col)
                        col += 1
                        if col >= 5:
                            col = 0
                            row += 1
            else:
                # 如果没有自定义颜色，使用默认颜色
                for color in default_colors:
                    btn = QPushButton()
                    btn.setFixedSize(35, 35)
                    btn.setStyleSheet(f"background-color: {color}; border-radius: 4px; border: 2px solid #e2e8f0;")
                    btn.clicked.connect(lambda checked, c=color, e=edge: self.set_edge_color_direct(e, c))
                    custom_color_grid.addWidget(btn, row, col)
                    col += 1
                    if col >= 5:
                        col = 0
                        row += 1
        except:
            # 如果QColorDialog相关操作失败，使用默认颜色
            for color in default_colors:
                btn = QPushButton()
                btn.setFixedSize(35, 35)
                btn.setStyleSheet(f"background-color: {color}; border-radius: 4px; border: 2px solid #e2e8f0;")
                btn.clicked.connect(lambda checked, c=color, e=edge: self.set_edge_color_direct(e, c))
                custom_color_grid.addWidget(btn, row, col)
                col += 1
                if col >= 5:
                    col = 0
                    row += 1
        
        layout.addLayout(custom_color_grid)
        
        # 更多颜色按钮
        more_color_btn = QPushButton('🎨 更多颜色')
        more_color_btn.clicked.connect(lambda: self.choose_edge_color(edge))
        more_color_btn.setStyleSheet("""
            QPushButton {
                background: #667eea;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
        """)
        layout.addWidget(more_color_btn)
        
        style_label = QLabel('线条样式:')
        layout.addWidget(style_label)
        style_combo = QComboBox()
        style_combo.addItems(['实线', '虚线', '点线'])
        styles = ['solid', 'dashed', 'dotted']
        if edge.style in styles:
            style_combo.setCurrentIndex(styles.index(edge.style))
        # 设置下拉菜单样式
        style_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #e2e8f0;
                border-radius: 4px;
                padding: 8px;
                background-color: white;
                color: #1e293b;
            }
            QComboBox:hover {
                border-color: #667eea;
            }
            QComboBox:editable {
                background-color: white;
            }
            QComboBox QAbstractItemView {
                border: 1px solid #e2e8f0;
                border-radius: 4px;
                background-color: white;
                selection-background-color: #667eea;
                selection-color: white;
            }
            QComboBox QAbstractItemView::item {
                padding: 8px 16px;
                color: #1e293b;
            }
            QComboBox QAbstractItemView::item:hover {
                background-color: #f1f5f9;
                color: #1e293b;
            }
        """)
        layout.addWidget(style_combo)
        
        arrow_check = QCheckBox('显示箭头')
        arrow_check.setChecked(edge.has_arrow)
        layout.addWidget(arrow_check)
        
        double_arrow_check = QCheckBox('双向箭头')
        double_arrow_check.setChecked(edge.has_double_arrow)
        layout.addWidget(double_arrow_check)
        
        def update_arrow_checks():
            if double_arrow_check.isChecked():
                arrow_check.setChecked(True)
            if not arrow_check.isChecked():
                double_arrow_check.setChecked(False)
        
        arrow_check.stateChanged.connect(lambda: update_arrow_checks())
        double_arrow_check.stateChanged.connect(lambda: update_arrow_checks())
        
        button_layout = QHBoxLayout()
        ok_btn = QPushButton('确定')
        cancel_btn = QPushButton('取消')
        
        def ok_clicked():
            old_state = {
                'text': edge.text,
                'style': edge.style,
                'has_arrow': edge.has_arrow,
                'has_double_arrow': edge.has_double_arrow
            }
            
            edge.text = text_edit.text()
            edge.style = styles[style_combo.currentIndex()]
            edge.has_arrow = arrow_check.isChecked()
            edge.has_double_arrow = double_arrow_check.isChecked()
            
            if hasattr(self, 'record_operation'):
                self.record_operation('edit_edge', {
                    'edge': edge,
                    'old_state': old_state,
                    'new_state': {
                        'text': edge.text,
                        'style': edge.style,
                        'has_arrow': edge.has_arrow,
                        'has_double_arrow': edge.has_double_arrow
                    }
                })
            self.update()
            dialog.accept()
        
        ok_btn.clicked.connect(ok_clicked)
        cancel_btn.clicked.connect(dialog.reject)
        
        button_layout.addWidget(ok_btn)
        button_layout.addWidget(cancel_btn)
        layout.addLayout(button_layout)
        
        dialog.setLayout(layout)
        dialog.exec_()
    
    def choose_edge_color(self, edge):
        color = QColorDialog.getColor(QColor(edge.color), self, '选择连线颜色')
        if color.isValid():
            old_color = edge.color
            edge.color = color.name()
            if hasattr(self, 'record_operation'):
                self.record_operation('edit_edge_color', {
                    'edge': edge,
                    'old_color': old_color,
                    'new_color': edge.color
                })
            self.update()
    
    def set_edge_color_direct(self, edge, color):
        old_color = edge.color
        edge.color = color
        if hasattr(self, 'record_operation'):
            self.record_operation('edit_edge_color', {
                'edge': edge,
                'old_color': old_color,
                'new_color': edge.color
            })
        self.update()
    
    def choose_node_color(self, node):
        color = QColorDialog.getColor(QColor(node.color), self, '选择颜色')
        if color.isValid():
            old_color = node.color
            node.color = color.name()
            if hasattr(self, 'record_operation'):
                self.record_operation('edit_node_color', {
                    'node': node, 
                    'old_color': old_color, 
                    'new_color': node.color
                })
            self.update()
    
    def set_node_color_direct(self, node, color):
        old_color = node.color
        node.color = color
        if hasattr(self, 'record_operation'):
            self.record_operation('edit_node_color', {
                'node': node, 
                'old_color': old_color, 
                'new_color': node.color
            })
        self.update()
    
    def edit_container(self, container):
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QPushButton, QLineEdit, QComboBox, QLabel, QSpinBox
        
        dialog = QDialog(self)
        dialog.setWindowTitle('编辑容器')
        dialog.resize(300, 250)
        
        layout = QVBoxLayout()
        
        text_label = QLabel('容器文本:')
        layout.addWidget(text_label)
        text_edit = QLineEdit(container.text)
        layout.addWidget(text_edit)
        
        # 长度选择
        length_label = QLabel('容器长度:')
        layout.addWidget(length_label)
        length_spin = QSpinBox()
        length_spin.setRange(1, 20)
        length_spin.setValue(container.length)
        length_spin.setStyleSheet("""
            QSpinBox {
                border: 1px solid #e2e8f0;
                border-radius: 4px;
                padding: 8px;
                background-color: white;
                color: #1e293b;
            }
        """)
        layout.addWidget(length_spin)
        
        # 自定义颜色显示区域
        color_label = QLabel('自定义颜色:')
        layout.addWidget(color_label)
        
        custom_color_grid = QGridLayout()
        custom_color_grid.setSpacing(5)
        custom_color_grid.setContentsMargins(0, 0, 0, 0)
        
        row = 0
        col = 0
        
        # 默认颜色列表
        default_colors = [
            '#667eea', '#764ba2', '#f093fb', '#4facfe', '#43e97b',
            '#fa709a', '#fee140', '#00f2fe', '#92fe9d', '#fecdd3'
        ]
        
        try:
            from PyQt5.QtGui import QColorDialog
            
            # 获取用户在颜色盘里设置的自定义颜色
            custom_color_count = QColorDialog.customCount()
            
            if custom_color_count > 0:
                # 使用用户的自定义颜色
                for i in range(custom_color_count):
                    try:
                        color = QColorDialog.customColor(i)
                        if color.isValid():
                            btn = QPushButton()
                            btn.setFixedSize(35, 35)
                            btn.setStyleSheet(f"background-color: {color.name()}; border-radius: 4px; border: 2px solid #e2e8f0;")
                            btn.clicked.connect(lambda checked, c=color.name(), cnt=container: self.set_container_color_direct(cnt, c))
                            custom_color_grid.addWidget(btn, row, col)
                            col += 1
                            if col >= 5:
                                col = 0
                                row += 1
                    except:
                        # 如果获取自定义颜色失败，使用默认颜色
                        break
                
                # 如果没有成功加载任何自定义颜色，使用默认颜色
                if row == 0 and col == 0:
                    for color in default_colors:
                        btn = QPushButton()
                        btn.setFixedSize(35, 35)
                        btn.setStyleSheet(f"background-color: {color}; border-radius: 4px; border: 2px solid #e2e8f0;")
                        btn.clicked.connect(lambda checked, c=color, cnt=container: self.set_container_color_direct(cnt, c))
                        custom_color_grid.addWidget(btn, row, col)
                        col += 1
                        if col >= 5:
                            col = 0
                            row += 1
            else:
                # 如果没有自定义颜色，使用默认颜色
                for color in default_colors:
                    btn = QPushButton()
                    btn.setFixedSize(35, 35)
                    btn.setStyleSheet(f"background-color: {color}; border-radius: 4px; border: 2px solid #e2e8f0;")
                    btn.clicked.connect(lambda checked, c=color, cnt=container: self.set_container_color_direct(cnt, c))
                    custom_color_grid.addWidget(btn, row, col)
                    col += 1
                    if col >= 5:
                        col = 0
                        row += 1
        except:
            # 如果QColorDialog相关操作失败，使用默认颜色
            for color in default_colors:
                btn = QPushButton()
                btn.setFixedSize(35, 35)
                btn.setStyleSheet(f"background-color: {color}; border-radius: 4px; border: 2px solid #e2e8f0;")
                btn.clicked.connect(lambda checked, c=color, cnt=container: self.set_container_color_direct(cnt, c))
                custom_color_grid.addWidget(btn, row, col)
                col += 1
                if col >= 5:
                    col = 0
                    row += 1
        
        layout.addLayout(custom_color_grid)
        
        # 更多颜色按钮
        more_color_btn = QPushButton('🎨 更多颜色')
        more_color_btn.clicked.connect(lambda: self.choose_container_color(container))
        more_color_btn.setStyleSheet("""
            QPushButton {
                background: #667eea;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
        """)
        layout.addWidget(more_color_btn)
        
        button_layout = QHBoxLayout()
        ok_btn = QPushButton('确定')
        cancel_btn = QPushButton('取消')
        
        def ok_clicked():
            old_text = container.text
            old_length = container.length
            container.text = text_edit.text()
            container.length = length_spin.value()
            
            if hasattr(self, 'record_operation'):
                if old_text != container.text:
                    self.record_operation('edit_container', {
                        'container': container, 
                        'old_text': old_text, 
                        'new_text': container.text
                    })
                if old_length != container.length:
                    self.record_operation('edit_container_length', {
                        'container': container, 
                        'old_length': old_length, 
                        'new_length': container.length
                    })
            self.update()
            dialog.accept()
        
        ok_btn.clicked.connect(ok_clicked)
        cancel_btn.clicked.connect(dialog.reject)
        
        button_layout.addWidget(ok_btn)
        button_layout.addWidget(cancel_btn)
        layout.addLayout(button_layout)
        
        dialog.setLayout(layout)
        dialog.exec_()
    
    def choose_container_color(self, container):
        color = QColorDialog.getColor(QColor(container.color), self, '选择容器颜色')
        if color.isValid():
            old_color = container.color
            container.color = color.name()
            if hasattr(self, 'record_operation'):
                self.record_operation('edit_container_color', {
                    'container': container,
                    'old_color': old_color,
                    'new_color': container.color
                })
            self.update()
    
    def set_container_color_direct(self, container, color):
        old_color = container.color
        container.color = color
        if hasattr(self, 'record_operation'):
            self.record_operation('edit_container_color', {
                'container': container,
                'old_color': old_color,
                'new_color': container.color
            })
        self.update()
    
    def add_node(self, x, y, text=''):
        node = CanvasNode(x, y, text, self.current_color, self.current_shape)
        self.nodes.append(node)
        self.selected_node = node
        self.record_operation('add_node', {'node': node})
        self.update()
    
    def add_node_with_shape(self, x, y, shape):
        node = CanvasNode(x, y, '', self.current_color, shape)
        self.nodes.append(node)
        self.selected_node = node
        self.record_operation('add_node', {'node': node})
        self.update()
    
    def add_stack(self, x, y, length=5):
        stack = StackContainer(x, y, length, self.current_color)
        self.containers.append(stack)
        self.selected_container = stack
        self.record_operation('add_container', {'container': stack})
        self.update()
    
    def add_queue(self, x, y, length=5):
        queue = QueueContainer(x, y, length, self.current_color)
        self.containers.append(queue)
        self.selected_container = queue
        self.record_operation('add_container', {'container': queue})
        self.update()
    
    def delete_selected_container(self):
        if self.selected_container:
            deleted_container = self.selected_container
            self.record_operation('delete_container', {'container': deleted_container})
            self.containers.remove(deleted_container)
            self.selected_container = None
            self.update()
    
    def container_push(self, container):
        item, ok = QInputDialog.getText(self, '入栈', '请输入元素内容:')
        if ok and item.strip():
            if container.push(item.strip()):
                self.record_operation('container_push', {
                    'container': container,
                    'item': item.strip()
                })
                self.update()
            else:
                QMessageBox.warning(self, '提示', '栈已满！')
    
    def container_pop(self, container):
        item = container.pop()
        if item:
            self.record_operation('container_pop', {
                'container': container,
                'item': item
            })
            self.update()
    
    def container_enqueue(self, container):
        item, ok = QInputDialog.getText(self, '入队', '请输入元素内容:')
        if ok and item.strip():
            if container.enqueue(item.strip()):
                self.record_operation('container_enqueue', {
                    'container': container,
                    'item': item.strip()
                })
                self.update()
            else:
                QMessageBox.warning(self, '提示', '队列已满！')
    
    def container_dequeue(self, container):
        item = container.dequeue()
        if item:
            self.record_operation('container_dequeue', {
                'container': container,
                'item': item
            })
            self.update()
    
    def clear_container_items(self, container):
        reply = QMessageBox.question(self, '确认', '确定要清空容器所有元素吗？',
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            items_backup = container.items.copy()
            container.clear()
            self.record_operation('clear_container_items', {
                'container': container,
                'items': items_backup
            })
            self.update()
    
    def clear_container_pop_sequence(self, container):
        container.pop_sequence.clear()
        self.update()
    
    def delete_selected_node(self):
        if self.selected_node:
            # 记录要删除的节点和相关边
            removed_edges = [e for e in self.edges 
                          if e.start_node == self.selected_node or e.end_node == self.selected_node]
            deleted_node = self.selected_node
            
            self.record_operation('delete_node', {
                'node': deleted_node,
                'edges': removed_edges
            })
            
            self.edges = [e for e in self.edges 
                         if e.start_node != self.selected_node and e.end_node != self.selected_node]
            self.nodes.remove(self.selected_node)
            self.selected_node = None
            self.update()
    
    def delete_selected_edge(self):
        if self.selected_edge:
            # 记录要删除的边
            deleted_edge = self.selected_edge
            self.record_operation('delete_edge', {'edge': deleted_edge})
            
            self.edges.remove(self.selected_edge)
            self.selected_edge = None
            self.update()
    
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Delete:
            # 删除选中的元素
            if self.selected_node:
                self.delete_selected_node()
            elif self.selected_edge:
                self.delete_selected_edge()
            elif self.selected_container:
                self.delete_selected_container()
        elif event.key() == Qt.Key_Z and (event.modifiers() & Qt.ControlModifier):
            # Ctrl+Z 撤销操作
            self.undo()
        elif event.key() == Qt.Key_Y and (event.modifiers() & Qt.ControlModifier):
            # Ctrl+Y 重做操作
            self.redo()
    
    def clear_all(self):
        self.nodes = []
        self.edges = []
        self.containers = []
        self.selected_node = None
        self.selected_edge = None
        self.selected_container = None
        self.update()
    
    def dump_canvas_dict(self):
        node_id_map = {node: node.id for node in self.nodes}
        return {
            'nodes': [node.to_dict() for node in self.nodes],
            'edges': [edge.to_dict(node_id_map) for edge in self.edges],
            'containers': [container.to_dict() for container in self.containers]
        }

    def load_canvas_dict(self, data):
        self.nodes = [CanvasNode.from_dict(n) for n in data.get('nodes', [])]
        node_map = {n.id: n for n in self.nodes}
        self.edges = [CanvasEdge.from_dict(e, node_map) for e in data.get('edges', [])]

        self.containers = []
        for container_data in data.get('containers', []):
            container_type = container_data.get('type')
            if container_type == 'StackContainer':
                container = StackContainer.from_dict(container_data)
            elif container_type == 'QueueContainer':
                container = QueueContainer.from_dict(container_data)
            else:
                continue
            self.containers.append(container)

        self.selected_node = None
        self.selected_edge = None
        self.selected_container = None
        self.update()

    def save_to_file(self, filename):
        data = self.dump_canvas_dict()
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load_from_file(self, filename):
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.load_canvas_dict(data)


class CloudFilesDialog(QDialog):
    """云端文件列表：刷新、打开、删除。"""

    def __init__(self, canvas_widget, file_api: FileApiClient, user_id: int, parent=None):
        super().__init__(parent)
        self._cw = canvas_widget
        self._file_api = file_api
        self._user_id = user_id
        self.setWindowTitle('我的文件（云端）')
        self.resize(560, 420)

        layout = QVBoxLayout(self)
        self._list = QListWidget()
        self._list.setSelectionMode(QAbstractItemView.SingleSelection)
        layout.addWidget(self._list)

        btn_row = QHBoxLayout()
        refresh_btn = QPushButton('刷新')
        refresh_btn.clicked.connect(self._fetch_list)
        open_btn = QPushButton('打开选中')
        open_btn.clicked.connect(self._open_selected)
        del_btn = QPushButton('删除选中')
        del_btn.clicked.connect(self._delete_selected)
        close_btn = QPushButton('关闭')
        close_btn.clicked.connect(self.reject)
        btn_row.addWidget(refresh_btn)
        btn_row.addWidget(open_btn)
        btn_row.addWidget(del_btn)
        btn_row.addStretch()
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

        self._fetch_list()

    def _fetch_list(self):
        QApplication.setOverrideCursor(Qt.WaitCursor)

        def on_ok(rows):
            QApplication.restoreOverrideCursor()
            self._list.clear()
            for row in rows:
                fid = row.get('file_id')
                if fid is None:
                    continue
                fn = row.get('filename', '')
                ua = row.get('updated_at', '') or row.get('created_at', '')
                label = f"{fn}  (id={fid})  更新: {ua}" if ua else f"{fn}  (id={fid})"
                it = QListWidgetItem(label)
                it.setData(Qt.UserRole, int(fid))
                self._list.addItem(it)

        def on_err(msg):
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, '加载失败', msg)

        self._file_api.list_files(self._user_id, on_ok=on_ok, on_err=on_err)

    def _open_selected(self):
        item = self._list.currentItem()
        if not item:
            QMessageBox.information(self, '提示', '请先选择一个文件')
            return
        fid = int(item.data(Qt.UserRole))
        QApplication.setOverrideCursor(Qt.WaitCursor)

        def on_ok(data):
            QApplication.restoreOverrideCursor()
            if not self._cw.confirm_load_cloud_overwrite():
                return
            self._cw.canvas.load_canvas_dict(data)
            self.accept()

        def on_err(msg):
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, '打开失败', msg)

        self._file_api.get_file_detail(fid, on_ok=on_ok, on_err=on_err)

    def _delete_selected(self):
        item = self._list.currentItem()
        if not item:
            QMessageBox.information(self, '提示', '请先选择一个文件')
            return
        fid = int(item.data(Qt.UserRole))
        reply = QMessageBox.question(
            self,
            '确认删除',
            f'确定删除文件 id={fid} 吗？此操作不可恢复。',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)

        def on_ok():
            QApplication.restoreOverrideCursor()
            QMessageBox.information(self, '成功', '已删除')
            self._fetch_list()

        def on_err(msg):
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, '删除失败', msg)

        self._file_api.delete_file(self._user_id, fid, on_ok=on_ok, on_err=on_err)


class CustomCanvasWidget(QWidget):
    def __init__(self, parent=None, user_info=None):
        super().__init__(parent)
        self.user_info = user_info or {}
        self.file_api = FileApiClient(self)
        self.canvas = CustomCanvas()
        self._cloud_save_btn = None
        self._my_files_btn = None
        self.__init_ui()
        self._sync_cloud_buttons_enabled()
    
    def __init_ui(self):
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        toolbar = self.__create_toolbar()
        main_layout.addWidget(toolbar, 1)
        
        main_layout.addWidget(self.canvas, 5)
        
        self.setLayout(main_layout)
    
    def __create_toolbar(self):
        toolbar = QFrame()
        toolbar.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 8px;
                border: 2px solid #e2e8f0;
            }
        """)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)
        
        title = QLabel('🎨 画布工具箱')
        title.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                color: #667eea;
            }
        """)
        layout.addWidget(title)
        
        node_group = QGroupBox('📦 节点操作')
        node_layout = QVBoxLayout()
        
        add_btn = QPushButton('➕ 添加节点')
        add_btn.clicked.connect(self.add_node)
        add_btn.setStyleSheet("""
            QPushButton {
                background: #667eea;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #5a67d8;
            }
        """)
        node_layout.addWidget(add_btn)
        
        delete_btn = QPushButton('🗑️ 删除选中')
        delete_btn.clicked.connect(self.delete_node)
        delete_btn.setStyleSheet("""
            QPushButton {
                background: #ef4444;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #dc2626;
            }
        """)
        node_layout.addWidget(delete_btn)
        
        edit_btn = QPushButton('✏️ 编辑文本')
        edit_btn.clicked.connect(self.edit_node_text)
        edit_btn.setStyleSheet("""
            QPushButton {
                background: #f59e0b;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #d97706;
            }
        """)
        node_layout.addWidget(edit_btn)
        
        node_group.setLayout(node_layout)
        layout.addWidget(node_group)
        
        color_group = QGroupBox('🎨 颜色设置')
        color_layout = QVBoxLayout()
        
        color_btn = QPushButton('🎨 选择颜色')
        color_btn.clicked.connect(self.choose_color)
        color_btn.setStyleSheet("""
            QPushButton {
                background: #10b981;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #059669;
            }
        """)
        color_layout.addWidget(color_btn)
        
        color_group.setLayout(color_layout)
        layout.addWidget(color_group)
        
        line_group = QGroupBox('🔗 连线设置')
        line_layout = QVBoxLayout()
        
        style_label = QLabel('线条样式:')
        line_layout.addWidget(style_label)
        
        self.style_combo = QComboBox()
        self.style_combo.addItems(['实线', '虚线', '点线'])
        self.style_combo.currentIndexChanged.connect(self.change_line_style)
        line_layout.addWidget(self.style_combo)
        
        self.arrow_check = QCheckBox('显示箭头')
        self.arrow_check.setChecked(True)
        self.arrow_check.stateChanged.connect(self.change_arrow)
        line_layout.addWidget(self.arrow_check)
        
        self.double_arrow_check = QCheckBox('双向箭头')
        self.double_arrow_check.setChecked(False)
        self.double_arrow_check.stateChanged.connect(self.change_double_arrow)
        line_layout.addWidget(self.double_arrow_check)
        
        hint = QLabel('💡 提示:\n左键拖拽移动节点\n右键拖动创建连线')
        hint.setStyleSheet("""
            QLabel {
                color: #64748b;
                font-size: 12px;
                padding: 8px;
                background: #f1f5f9;
                border-radius: 4px;
            }
        """)
        line_layout.addWidget(hint)
        
        line_group.setLayout(line_layout)
        layout.addWidget(line_group)
        
        file_group = QGroupBox('💾 文件操作')
        file_layout = QVBoxLayout()
        
        save_btn = QPushButton('💾 保存')
        save_btn.clicked.connect(self.save_file)
        save_btn.setStyleSheet("""
            QPushButton {
                background: #3b82f6;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #2563eb;
            }
        """)
        file_layout.addWidget(save_btn)
        
        load_btn = QPushButton('📂 打开')
        load_btn.clicked.connect(self.load_file)
        load_btn.setStyleSheet("""
            QPushButton {
                background: #8b5cf6;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #7c3aed;
            }
        """)
        file_layout.addWidget(load_btn)

        self._cloud_save_btn = QPushButton('☁️ 保存到云端')
        self._cloud_save_btn.clicked.connect(self.save_to_cloud)
        self._cloud_save_btn.setStyleSheet("""
            QPushButton {
                background: #0d9488;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #0f766e;
            }
            QPushButton:disabled {
                background: #94a3b8;
            }
        """)
        file_layout.addWidget(self._cloud_save_btn)

        self._my_files_btn = QPushButton('📋 我的文件')
        self._my_files_btn.clicked.connect(self.show_cloud_files_dialog)
        self._my_files_btn.setStyleSheet("""
            QPushButton {
                background: #0ea5e9;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #0284c7;
            }
            QPushButton:disabled {
                background: #94a3b8;
            }
        """)
        file_layout.addWidget(self._my_files_btn)
        
        clear_btn = QPushButton('🧹 清空画布')
        clear_btn.clicked.connect(self.clear_canvas)
        clear_btn.setStyleSheet("""
            QPushButton {
                background: #64748b;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #475569;
            }
        """)
        file_layout.addWidget(clear_btn)
        
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)
        
        # 容器操作组
        container_group = QGroupBox('📦 容器操作')
        container_layout = QVBoxLayout()
        
        add_stack_btn = QPushButton('📚 添加栈')
        add_stack_btn.clicked.connect(self.add_stack)
        add_stack_btn.setStyleSheet("""
            QPushButton {
                background: #f59e0b;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #d97706;
            }
        """)
        container_layout.addWidget(add_stack_btn)
        
        add_queue_btn = QPushButton('📋 添加队列')
        add_queue_btn.clicked.connect(self.add_queue)
        add_queue_btn.setStyleSheet("""
            QPushButton {
                background: #ef4444;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #dc2626;
            }
        """)
        container_layout.addWidget(add_queue_btn)
        
        container_group.setLayout(container_layout)
        layout.addWidget(container_group)
        
        # 模板区域 - 树结构
        tree_group = QGroupBox('🌳 树结构')
        tree_layout = QVBoxLayout()
        
        tree_templates = [
            ('bst', '二叉搜索树', '#06b6d4'),
            ('avl', 'AVL平衡树', '#0891b2'),
            ('rbt', '🔴⚫ 红黑树', '#dc2626'),
            ('heap', '📦 最大堆', '#16a34a'),
            ('huffman', '📜 哈夫曼树', '#22c55e'),
            ('bplus', '🌲 B+树索引', '#15803d')
        ]
        
        for key, name, color in tree_templates:
            btn = QPushButton(name)
            btn.clicked.connect(lambda checked, k=key: self.load_template(k))
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {color};
                    color: white;
                    border: none;
                    padding: 8px;
                    border-radius: 6px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    filter: brightness(0.9);
                }}
            """)
            tree_layout.addWidget(btn)
        
        tree_group.setLayout(tree_layout)
        layout.addWidget(tree_group)
        
        # 模板区域 - 图结构
        graph_group = QGroupBox('🕸️ 基础图')
        graph_layout = QVBoxLayout()
        
        graph_templates = [
            ('graph', '有向图', '#7c3aed'),
            ('ugraph', '无向图', '#a855f7'),
            ('dag', 'DAG拓扑图', '#8b5cf6')
        ]
        
        for key, name, color in graph_templates:
            btn = QPushButton(name)
            btn.clicked.connect(lambda checked, k=key: self.load_template(k))
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {color};
                    color: white;
                    border: none;
                    padding: 8px;
                    border-radius: 6px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    filter: brightness(0.9);
                }}
            """)
            graph_layout.addWidget(btn)
        
        graph_group.setLayout(graph_layout)
        layout.addWidget(graph_group)
        
        # 模板区域 - 高级图（展示画布功能）
        adv_group = QGroupBox('⚡ 高级演示图')
        adv_layout = QVBoxLayout()
        
        adv_templates = [
            ('weighted', '📐 带权图', '#0ea5e9'),
            ('network', '🌊 网络流', '#0284c7'),
            ('critical', '⏱️ 关键路径', '#0369a1'),
            ('adjlist', '📋 邻接表', '#0891b2'),
            ('trie', '🌲 Trie前缀树', '#14b8a6')
        ]
        
        for key, name, color in adv_templates:
            btn = QPushButton(name)
            btn.clicked.connect(lambda checked, k=key: self.load_template(k))
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {color};
                    color: white;
                    border: none;
                    padding: 8px;
                    border-radius: 6px;
                    font-weight: bold;
                    font-size: 12px;
                }}
                QPushButton:hover {{
                    filter: brightness(0.9);
                }}
            """)
            adv_layout.addWidget(btn)
        
        adv_group.setLayout(adv_layout)
        layout.addWidget(adv_group)
        
        # 模板区域 - 线性结构
        linear_group = QGroupBox('🔗 线性结构')
        linear_layout = QVBoxLayout()
        
        linear_templates = [
            ('slist', '单链表', '#ea580c'),
            ('linkedlist', '双向链表', '#f97316'),
            ('clist', '循环链表', '#fb923c'),
            ('stack', '📚 栈演示', '#ef4444'),
            ('queue', '📋 队列演示', '#f87171')
        ]
        
        for key, name, color in linear_templates:
            btn = QPushButton(name)
            btn.clicked.connect(lambda checked, k=key: self.load_template(k))
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {color};
                    color: white;
                    border: none;
                    padding: 8px;
                    border-radius: 6px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    filter: brightness(0.9);
                }}
            """)
            linear_layout.addWidget(btn)
        
        linear_group.setLayout(linear_layout)
        layout.addWidget(linear_group)
        
        layout.addStretch()
        toolbar.setLayout(layout)
        
        scroll = QScrollArea()
        scroll.setWidget(toolbar)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
        """)
        
        return scroll

    def _cloud_user_id(self):
        uid = self.user_info.get('user_id')
        if uid is None:
            return None
        try:
            return int(uid)
        except (TypeError, ValueError):
            return None

    def _sync_cloud_buttons_enabled(self):
        ok = self._cloud_user_id() is not None
        tip = '' if ok else '请先登录（非离线模式）后使用云端文件功能'
        for btn in (self._cloud_save_btn, self._my_files_btn):
            if btn is not None:
                btn.setEnabled(ok)
                btn.setToolTip(tip)

    def confirm_load_cloud_overwrite(self):
        if not (self.canvas.nodes or self.canvas.edges or self.canvas.containers):
            return True
        r = QMessageBox.question(
            self,
            '确认',
            '当前画布已有内容，是否用云端文件覆盖？',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        return r == QMessageBox.Yes

    def save_to_cloud(self):
        uid = self._cloud_user_id()
        if uid is None:
            QMessageBox.information(
                self, '提示', '请先使用账号登录（在线模式），再保存到云端。'
            )
            return
        default_name = f"画布_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filename, ok = QInputDialog.getText(
            self, '保存到云端', '文件名:', text=default_name
        )
        if not ok:
            return
        filename = (filename or '').strip()
        if not filename:
            QMessageBox.warning(self, '提示', '文件名不能为空')
            return
        if not filename.lower().endswith('.json'):
            filename += '.json'

        json_content = json.dumps(
            self.canvas.dump_canvas_dict(), ensure_ascii=False
        )
        QApplication.setOverrideCursor(Qt.WaitCursor)

        def on_ok(file_id, msg):
            QApplication.restoreOverrideCursor()
            QMessageBox.information(
                self, '成功', f'{msg}\nfile_id: {file_id}'
            )

        def on_err(msg):
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, '保存失败', msg)

        self.file_api.create_file(uid, filename, json_content, on_ok=on_ok, on_err=on_err)

    def show_cloud_files_dialog(self):
        uid = self._cloud_user_id()
        if uid is None:
            QMessageBox.information(
                self, '提示', '请先使用账号登录（在线模式），再管理云端文件。'
            )
            return
        dlg = CloudFilesDialog(self, self.file_api, uid, parent=self)
        dlg.exec_()
    
    def add_node(self):
        text, ok = QInputDialog.getText(self, '添加节点', '节点文本:')
        if ok:
            x = self.canvas.width() // 2
            y = self.canvas.height() // 2
            self.canvas.add_node(x, y, text)
    
    def delete_node(self):
        if self.canvas.selected_container:
            self.canvas.delete_selected_container()
        elif self.canvas.selected_node:
            self.canvas.delete_selected_node()
        elif self.canvas.selected_edge:
            self.canvas.delete_selected_edge()
    
    def edit_node_text(self):
        if self.canvas.selected_node:
            text, ok = QInputDialog.getText(self, '编辑节点', '新文本:', 
                                             text=self.canvas.selected_node.text)
            if ok:
                self.canvas.selected_node.text = text
                self.canvas.update()
    
    def choose_color(self):
        color = QColorDialog.getColor(QColor(self.canvas.current_color), self, '选择颜色')
        if color.isValid():
            self.canvas.current_color = color.name()
            if self.canvas.selected_node:
                self.canvas.selected_node.color = color.name()
                self.canvas.update()
    
    def change_line_style(self, index):
        styles = ['solid', 'dashed', 'dotted']
        self.canvas.current_line_style = styles[index]
    
    def change_arrow(self, state):
        self.canvas.current_has_arrow = (state == Qt.Checked)
        if not self.canvas.current_has_arrow:
            self.double_arrow_check.setChecked(False)
            self.canvas.current_has_double_arrow = False
    
    def change_double_arrow(self, state):
        self.canvas.current_has_double_arrow = (state == Qt.Checked)
        if self.canvas.current_has_double_arrow:
            self.arrow_check.setChecked(True)
            self.canvas.current_has_arrow = True
    
    def add_stack(self):
        x = self.canvas.width() // 2
        y = self.canvas.height() // 2
        self.canvas.add_stack(x, y)
    
    def add_queue(self):
        x = self.canvas.width() // 2
        y = self.canvas.height() // 2
        self.canvas.add_queue(x, y)
    
    def load_template(self, template_type):
        self.canvas.clear_all()
        
        center_x = self.canvas.width() // 2
        center_y = self.canvas.height() // 2
        
        if template_type == 'bst':
            vals = sorted(random.sample(range(10, 99), 7))
            nodes = {}
            root_x, root_y = center_x, 100
            nodes['root'] = CanvasNode(root_x, root_y, str(vals[3]), '#667eea')
            
            level2_y = root_y + 110
            nodes['l'] = CanvasNode(root_x - 150, level2_y, str(vals[1]), '#667eea')
            nodes['r'] = CanvasNode(root_x + 150, level2_y, str(vals[5]), '#667eea')
            
            level3_y = level2_y + 110
            nodes['ll'] = CanvasNode(root_x - 240, level3_y, str(vals[0]), '#667eea')
            nodes['lr'] = CanvasNode(root_x - 60, level3_y, str(vals[2]), '#667eea')
            nodes['rl'] = CanvasNode(root_x + 60, level3_y, str(vals[4]), '#667eea')
            nodes['rr'] = CanvasNode(root_x + 240, level3_y, str(vals[6]), '#667eea')
            
            for node in nodes.values():
                self.canvas.nodes.append(node)
            
            edges = [
                ('root', 'l'), ('root', 'r'),
                ('l', 'll'), ('l', 'lr'),
                ('r', 'rl'), ('r', 'rr')
            ]
            for start, end in edges:
                edge = CanvasEdge(nodes[start], nodes[end])
                edge.style = 'solid'
                edge.has_arrow = False
                self.canvas.edges.append(edge)
        
        elif template_type == 'rbt':
            vals = sorted(random.sample(range(10, 99), 7))
            nodes = {}
            root_x, root_y = center_x, 80
            nodes['root'] = CanvasNode(root_x, root_y, f'{vals[3]} B', '#1e293b')
            
            level2_y = root_y + 110
            nodes['l'] = CanvasNode(root_x - 180, level2_y, f'{vals[1]} R', '#dc2626')
            nodes['r'] = CanvasNode(root_x + 180, level2_y, f'{vals[5]} R', '#dc2626')
            
            level3_y = level2_y + 100
            nodes['ll'] = CanvasNode(root_x - 270, level3_y, f'{vals[0]} B', '#1e293b')
            nodes['lr'] = CanvasNode(root_x - 90, level3_y, f'{vals[2]} B', '#1e293b')
            nodes['rl'] = CanvasNode(root_x + 90, level3_y, f'{vals[4]} B', '#1e293b')
            nodes['rr'] = CanvasNode(root_x + 270, level3_y, f'{vals[6]} B', '#1e293b')
            
            for node in nodes.values():
                self.canvas.nodes.append(node)
            
            edges = [('root', 'l'), ('root', 'r'), ('l', 'll'), ('l', 'lr'), 
                     ('r', 'rl'), ('r', 'rr')]
            for start, end in edges:
                edge = CanvasEdge(nodes[start], nodes[end])
                edge.style = 'solid'
                edge.has_arrow = False
                self.canvas.edges.append(edge)
        
        elif template_type == 'bplus':
            nodes = {}
            root_y = 100
            nodes['root'] = CanvasNode(center_x, root_y, '30', '#16a34a', 'rectangle')
            
            level2_y = root_y + 130
            nodes['n1'] = CanvasNode(center_x - 250, level2_y, '15,20', '#22c55e', 'rectangle')
            nodes['n2'] = CanvasNode(center_x + 250, level2_y, '30,40', '#22c55e', 'rectangle')
            
            level3_y = level2_y + 130
            leaf_nodes = ['5,10', '15', '20,25', '30,35', '40,45', '50,55']
            leaf_positions = [
                center_x - 350, center_x - 210, center_x - 70,
                center_x + 70, center_x + 210, center_x + 350
            ]
            for i, label in enumerate(leaf_nodes):
                key = f'leaf{i}'
                nodes[key] = CanvasNode(leaf_positions[i], level3_y, label, '#4ade80', 'rectangle')
            
            for node in nodes.values():
                self.canvas.nodes.append(node)
            
            edges = [
                (nodes['root'], nodes['n1']),
                (nodes['root'], nodes['n2']),
                (nodes['n1'], nodes['leaf0']),
                (nodes['n1'], nodes['leaf1']),
                (nodes['n1'], nodes['leaf2']),
                (nodes['n2'], nodes['leaf3']),
                (nodes['n2'], nodes['leaf4']),
                (nodes['n2'], nodes['leaf5'])
            ]
            for start, end in edges:
                edge = CanvasEdge(start, end)
                edge.style = 'solid'
                edge.has_arrow = False
                self.canvas.edges.append(edge)
            
            for i in range(5):
                edge = CanvasEdge(nodes[f'leaf{i}'], nodes[f'leaf{i+1}'])
                edge.style = 'solid'
                edge.has_arrow = True
                edge.has_double_arrow = True
                edge.color = '#f59e0b'
                self.canvas.edges.append(edge)
        
        elif template_type == 'graph':
            positions = [
                (center_x, 100),
                (center_x - 150, 200),
                (center_x + 150, 200),
                (center_x - 200, 350),
                (center_x, 350),
                (center_x + 200, 350)
            ]
            labels = ['A', 'B', 'C', 'D', 'E', 'F']
            
            nodes = {}
            for i, (x, y) in enumerate(positions):
                nodes[labels[i]] = CanvasNode(x, y, labels[i], '#7c3aed')
                self.canvas.nodes.append(nodes[labels[i]])
            
            edges_data = [
                ('A', 'B'), ('A', 'C'),
                ('B', 'D'), ('B', 'E'),
                ('C', 'E'), ('C', 'F'),
                ('D', 'E'),
                ('E', 'F')
            ]
            for start, end in edges_data:
                edge = CanvasEdge(nodes[start], nodes[end])
                edge.style = 'solid'
                edge.has_arrow = True
                self.canvas.edges.append(edge)
        
        elif template_type == 'ugraph':
            positions = [
                (center_x, 80),
                (center_x - 180, 180),
                (center_x + 180, 180),
                (center_x - 120, 320),
                (center_x + 120, 320),
                (center_x, 420)
            ]
            labels = ['1', '2', '3', '4', '5', '6']
            
            nodes = {}
            for i, (x, y) in enumerate(positions):
                nodes[labels[i]] = CanvasNode(x, y, labels[i], '#db2777')
                self.canvas.nodes.append(nodes[labels[i]])
            
            edges_data = [
                ('1', '2'), ('1', '3'),
                ('2', '3'), ('2', '4'),
                ('3', '5'),
                ('4', '5'), ('4', '6'),
                ('5', '6')
            ]
            for start, end in edges_data:
                edge = CanvasEdge(nodes[start], nodes[end])
                edge.style = 'solid'
                edge.has_arrow = False
                self.canvas.edges.append(edge)
        
        elif template_type == 'linkedlist':
            rand_data = random.sample(range(10, 99), 4)
            nodes = {}
            labels = ['Head'] + [str(x) for x in rand_data] + ['Tail']
            colors = ['#ea580c'] + ['#f97316'] * 4 + ['#ea580c']
            
            for i, label in enumerate(labels):
                x = 160 + i * 160
                nodes[label] = CanvasNode(x, center_y, label, colors[i], 'rectangle')
                self.canvas.nodes.append(nodes[label])
            
            for i in range(len(labels) - 1):
                edge = CanvasEdge(nodes[labels[i]], nodes[labels[i+1]])
                edge.style = 'solid'
                edge.has_arrow = True
                edge.has_double_arrow = True
                self.canvas.edges.append(edge)
        
        elif template_type == 'avl':
            vals = sorted(random.sample(range(10, 99), 7))
            nodes = {}
            root_x, root_y = center_x, 80
            nodes['root'] = CanvasNode(root_x, root_y, f'{vals[3]} B', '#0891b2', 'rectangle')
            
            level2_y = root_y + 120
            nodes['l'] = CanvasNode(root_x - 200, level2_y, f'{vals[1]} B', '#0891b2', 'rectangle')
            nodes['r'] = CanvasNode(root_x + 200, level2_y, f'{vals[5]} B', '#0891b2', 'rectangle')
            
            level3_y = level2_y + 110
            nodes['ll'] = CanvasNode(root_x - 300, level3_y, f'{vals[0]} B', '#0891b2', 'rectangle')
            nodes['lr'] = CanvasNode(root_x - 100, level3_y, f'{vals[2]} B', '#0891b2', 'rectangle')
            nodes['rl'] = CanvasNode(root_x + 100, level3_y, f'{vals[4]} B', '#0891b2', 'rectangle')
            nodes['rr'] = CanvasNode(root_x + 300, level3_y, f'{vals[6]} B', '#0891b2', 'rectangle')
            
            for node in nodes.values():
                self.canvas.nodes.append(node)
            
            edges = [('root', 'l'), ('root', 'r'), ('l', 'll'), ('l', 'lr'), ('r', 'rl'), ('r', 'rr')]
            for start, end in edges:
                edge = CanvasEdge(nodes[start], nodes[end])
                edge.style = 'solid'
                edge.has_arrow = False
                self.canvas.edges.append(edge)
        
        elif template_type == 'heap':
            vals = sorted(random.sample(range(20, 99), 8), reverse=True)
            nodes = {}
            root_x, root_y = center_x, 80
            nodes['n0'] = CanvasNode(root_x, root_y, str(vals[0]), '#16a34a')
            
            level2_y = root_y + 110
            nodes['n1'] = CanvasNode(root_x - 150, level2_y, str(vals[1]), '#16a34a')
            nodes['n2'] = CanvasNode(root_x + 150, level2_y, str(vals[2]), '#16a34a')
            
            level3_y = level2_y + 100
            nodes['n3'] = CanvasNode(root_x - 250, level3_y, str(vals[3]), '#22c55e')
            nodes['n4'] = CanvasNode(root_x - 50, level3_y, str(vals[4]), '#22c55e')
            nodes['n5'] = CanvasNode(root_x + 50, level3_y, str(vals[5]), '#22c55e')
            nodes['n6'] = CanvasNode(root_x + 250, level3_y, str(vals[6]), '#22c55e')
            
            level4_y = level3_y + 90
            nodes['n7'] = CanvasNode(root_x - 300, level4_y, str(vals[7]), '#4ade80')
            
            for node in nodes.values():
                self.canvas.nodes.append(node)
            
            edges = [('n0', 'n1'), ('n0', 'n2'), ('n1', 'n3'), ('n1', 'n4'), 
                     ('n2', 'n5'), ('n2', 'n6'), ('n3', 'n7')]
            for start, end in edges:
                edge = CanvasEdge(nodes[start], nodes[end])
                edge.style = 'solid'
                edge.has_arrow = False
                self.canvas.edges.append(edge)
        
        elif template_type == 'huffman':
            w = sorted(random.sample(range(1, 10), 5))
            nodes = {}
            root_x, root_y = center_x, 60
            
            total = sum(w)
            nodes['root'] = CanvasNode(root_x, root_y, str(total), '#22c55e')
            
            level2_y = root_y + 100
            nodes['n1'] = CanvasNode(root_x - 130, level2_y, str(sum(w[:2])), '#22c55e')
            nodes['n2'] = CanvasNode(root_x + 130, level2_y, str(sum(w[2:])), '#22c55e')
            
            level3_y = level2_y + 95
            nodes['a'] = CanvasNode(root_x - 200, level3_y, f'a:{w[0]}', '#4ade80', 'rectangle')
            nodes['n3'] = CanvasNode(root_x - 60, level3_y, str(w[1]), '#22c55e')
            nodes['c'] = CanvasNode(root_x + 60, level3_y, f'c:{w[2]}', '#4ade80', 'rectangle')
            nodes['d'] = CanvasNode(root_x + 200, level3_y, f'd:{w[3]}', '#4ade80', 'rectangle')
            
            level4_y = level3_y + 90
            nodes['b'] = CanvasNode(root_x - 60, level4_y, f'b:{w[4]}', '#86efac', 'rectangle')
            
            for node in nodes.values():
                self.canvas.nodes.append(node)
            
            edges = [
                ('root', 'n1'), ('root', 'n2'),
                ('n1', 'a'), ('n1', 'n3'), ('n2', 'c'), ('n2', 'd'),
                ('n3', 'b')
            ]
            for start, end in edges:
                edge = CanvasEdge(nodes[start], nodes[end])
                edge.style = 'solid'
                edge.has_arrow = False
                self.canvas.edges.append(edge)
        
        elif template_type == 'dag':
            positions = [
                (center_x, 80),
                (center_x - 180, 200),
                (center_x, 200),
                (center_x + 180, 200),
                (center_x - 100, 340),
                (center_x + 100, 340)
            ]
            labels = ['V1', 'V2', 'V3', 'V4', 'V5', 'V6']
            
            nodes = {}
            for i, (x, y) in enumerate(positions):
                nodes[labels[i]] = CanvasNode(x, y, labels[i], '#8b5cf6')
                self.canvas.nodes.append(nodes[labels[i]])
            
            edges_data = [
                ('V1', 'V2'), ('V1', 'V3'),
                ('V2', 'V4'), ('V2', 'V5'),
                ('V3', 'V5'),
                ('V4', 'V6'),
                ('V5', 'V6')
            ]
            for start, end in edges_data:
                edge = CanvasEdge(nodes[start], nodes[end])
                edge.style = 'solid'
                edge.has_arrow = True
                self.canvas.edges.append(edge)
        
        elif template_type == 'slist':
            rand_data = random.sample(range(10, 99), 4)
            nodes = {}
            labels = ['Head'] + [str(x) for x in rand_data] + ['∧']
            colors = ['#ea580c'] + ['#f97316'] * 4 + ['#ea580c']
            
            for i, label in enumerate(labels):
                x = 140 + i * 150
                nodes[label] = CanvasNode(x, center_y, label, colors[i], 'rectangle')
                self.canvas.nodes.append(nodes[label])
            
            for i in range(len(labels) - 1):
                edge = CanvasEdge(nodes[labels[i]], nodes[labels[i+1]])
                edge.style = 'solid'
                edge.has_arrow = True
                self.canvas.edges.append(edge)
        
        elif template_type == 'clist':
            rand_data = random.sample(range(10, 99), 5)
            labels = [str(x) for x in rand_data]
            
            nodes = {}
            for i, label in enumerate(labels):
                angle = 2 * math.pi * i / len(labels) - math.pi / 2
                x = center_x + int(180 * math.cos(angle))
                y = center_y + int(140 * math.sin(angle))
                nodes[label] = CanvasNode(x, y, label, '#fb923c', 'rectangle')
                self.canvas.nodes.append(nodes[label])
            
            for i in range(len(labels)):
                edge = CanvasEdge(nodes[labels[i]], nodes[labels[(i+1)%len(labels)]])
                edge.style = 'solid'
                edge.has_arrow = True
                self.canvas.edges.append(edge)
        
        elif template_type == 'stack':
            self.canvas.add_stack(center_x, center_y)
            stack = self.canvas.containers[-1]
            stack.items = random.sample([str(x) for x in range(10, 99)], 5)
            stack.pop_sequence = []
        
        elif template_type == 'queue':
            self.canvas.add_queue(center_x, center_y)
            queue = self.canvas.containers[-1]
            queue.items = random.sample([str(x) for x in range(10, 99)], 5)
            queue.pop_sequence = []
        
        elif template_type == 'weighted':
            positions = [
                (center_x, 80),
                (center_x - 180, 200),
                (center_x + 180, 200),
                (center_x - 100, 340),
                (center_x + 100, 340)
            ]
            labels = ['V0', 'V1', 'V2', 'V3', 'V4']
            
            nodes = {}
            for i, (x, y) in enumerate(positions):
                nodes[labels[i]] = CanvasNode(x, y, labels[i], '#0ea5e9', 'rectangle')
                self.canvas.nodes.append(nodes[labels[i]])
            
            edges = [
                ('V0', 'V1'), ('V0', 'V2'), ('V1', 'V2'),
                ('V1', 'V3'), ('V2', 'V3'), ('V2', 'V4'), ('V3', 'V4')
            ]
            for start, end in edges:
                edge = CanvasEdge(nodes[start], nodes[end])
                edge.style = 'solid'
                edge.has_arrow = True
                edge.text = str(random.randint(1, 20))
                edge.color = '#0ea5e9'
                self.canvas.edges.append(edge)
        
        elif template_type == 'network':
            positions = [
                (80, center_y - 80),
                (80, center_y + 80),
                (center_x - 100, center_y - 120),
                (center_x - 100, center_y),
                (center_x - 100, center_y + 120),
                (center_x + 100, center_y)
            ]
            labels = ['S1', 'S2', 'U1', 'U2', 'U3', 'T']
            
            nodes = {}
            colors = ['#0284c7', '#0284c7', '#0369a1', '#0369a1', '#0369a1', '#075985']
            for i, (x, y) in enumerate(positions):
                nodes[labels[i]] = CanvasNode(x, y, labels[i], colors[i])
                self.canvas.nodes.append(nodes[labels[i]])
            
            edges_list = [
                ('S1', 'U1'), ('S1', 'U2'), ('S2', 'U2'), ('S2', 'U3'),
                ('U1', 'T'), ('U2', 'T'), ('U3', 'T')
            ]
            edge_colors = ['#ef4444', '#f97316', '#eab308', '#22c55e', '#16a34a', '#06b6d4', '#3b82f6']
            
            for i, (start, end) in enumerate(edges_list):
                f = random.randint(1, 5)
                c = random.randint(f, 8)
                edge = CanvasEdge(nodes[start], nodes[end])
                edge.style = 'solid'
                edge.has_arrow = True
                edge.text = f'{f}/{c}'
                edge.color = edge_colors[i]
                self.canvas.edges.append(edge)
        
        elif template_type == 'critical':
            positions = [
                (100, center_y),
                (center_x - 180, center_y - 100),
                (center_x - 180, center_y + 100),
                (center_x, center_y),
                (center_x + 180, center_y)
            ]
            labels = ['V0', 'V1', 'V2', 'V3', 'V4']
            
            nodes = {}
            for i, (x, y) in enumerate(positions):
                nodes[labels[i]] = CanvasNode(x, y, labels[i], '#0369a1', 'rectangle')
                self.canvas.nodes.append(nodes[labels[i]])
            
            activities = [
                ('V0', 'V1', 'a=6', True),
                ('V0', 'V2', 'b=4', True),
                ('V1', 'V3', 'c=5', True),
                ('V2', 'V3', 'd=1', False),
                ('V1', 'V4', 'e=2', False),
                ('V3', 'V4', 'f=7', True)
            ]
            for start, end, act, is_critical in activities:
                edge = CanvasEdge(nodes[start], nodes[end])
                edge.style = 'solid' if is_critical else 'dashed'
                edge.has_arrow = True
                edge.text = act
                edge.color = '#ef4444' if is_critical else '#64748b'
                self.canvas.edges.append(edge)
        
        elif template_type == 'adjlist':
            headers = ['V0', 'V1', 'V2', 'V3', 'V4']
            for i, h in enumerate(headers):
                y = 100 + i * 85
                header = CanvasNode(120, y, h, '#0891b2', 'rectangle')
                self.canvas.nodes.append(header)
                
                nodes_text = ['→1', '→3', '∧'] if h == 'V0' else \
                            ['→0', '→2', '∧'] if h == 'V1' else \
                            ['→1', '→4', '∧'] if h == 'V2' else \
                            ['→0', '→4', '∧'] if h == 'V3' else \
                            ['→2', '→3', '∧']
                
                prev = header
                for j, txt in enumerate(nodes_text):
                    node = CanvasNode(200 + j * 90, y, txt, '#06b6d4', 'rectangle')
                    self.canvas.nodes.append(node)
                    
                    edge = CanvasEdge(prev, node)
                    edge.style = 'solid'
                    edge.has_arrow = True
                    edge.color = '#0891b2'
                    self.canvas.edges.append(edge)
                    prev = node
        
        elif template_type == 'trie':
            nodes = {}
            root_x, root_y = center_x, 80
            
            legend_y = 50
            legend1 = CanvasNode(120, legend_y, '中间节点', '#0d9488', 'rectangle')
            legend2 = CanvasNode(280, legend_y, '单词结束', '#16a34a', 'rectangle')
            self.canvas.nodes.append(legend1)
            self.canvas.nodes.append(legend2)
            
            nodes['root'] = CanvasNode(root_x, root_y, '', '#0d9488')
            
            level2_y = root_y + 100
            nodes['n1'] = CanvasNode(root_x - 200, level2_y, '', '#0d9488')
            nodes['n2'] = CanvasNode(root_x, level2_y, '', '#16a34a')
            nodes['n3'] = CanvasNode(root_x + 200, level2_y, '', '#0d9488')
            
            level3_y = level2_y + 100
            nodes['n4'] = CanvasNode(root_x - 250, level3_y, '', '#0d9488')
            nodes['n5'] = CanvasNode(root_x - 150, level3_y, '', '#16a34a')
            nodes['n6'] = CanvasNode(root_x + 50, level3_y, '', '#0d9488')
            nodes['n7'] = CanvasNode(root_x + 150, level3_y, '', '#16a34a')
            
            level4_y = level3_y + 100
            nodes['n8'] = CanvasNode(root_x - 250, level4_y, '', '#16a34a')
            nodes['n9'] = CanvasNode(root_x + 50, level4_y, '', '#16a34a')
            nodes['n10'] = CanvasNode(root_x + 150, level4_y, '', '#16a34a')
            
            for node in nodes.values():
                self.canvas.nodes.append(node)
            
            trie_edges = [
                ('root', 'n1', 'a'), ('root', 'n2', 'b'), ('root', 'n3', 't'),
                ('n1', 'n4', 'n'), ('n1', 'n5', 't'),
                ('n3', 'n6', 'e'), ('n3', 'n7', 'o'),
                ('n4', 'n8', 'd'),
                ('n6', 'n9', 'a'), ('n6', 'n10', 'n')
            ]
            for start, end, char in trie_edges:
                edge = CanvasEdge(nodes[start], nodes[end])
                edge.style = 'solid'
                edge.has_arrow = True
                edge.text = char
                edge.color = '#14b8a6'
                self.canvas.edges.append(edge)
        
        self.canvas.update()
    
    def save_file(self):
        filename, _ = QFileDialog.getSaveFileName(
            self, '保存数据结构', '', 'JSON Files (*.json)'
        )
        if filename:
            if not filename.endswith('.json'):
                filename += '.json'
            self.canvas.save_to_file(filename)
            QMessageBox.information(self, '成功', '保存成功！')
    
    def load_file(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, '打开数据结构', '', 'JSON Files (*.json)'
        )
        if filename:
            self.canvas.load_from_file(filename)
            QMessageBox.information(self, '成功', '加载成功！')
    
    def clear_canvas(self):
        reply = QMessageBox.question(
            self, '确认', '确定要清空画布吗？',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.canvas.clear_all()
