from PySide6.QtCore import Qt, QTimer, QRect
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from config import BUBBLE


class SpeechBubble(QWidget):
    """无边框、置顶且鼠标穿透的文字气泡窗口。"""
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.text = ""
        self.font = QFont(BUBBLE.font_family, BUBBLE.font_size)
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.hide)

    def show_text(self, text, duration_ms=None):
        if duration_ms is None:
            duration_ms = BUBBLE.duration_ms

        # 根据文字长度动态计算气泡宽度。
        self.text = text
        painter = QPainter()
        painter.setFont(self.font)
        text_width = painter.fontMetrics().horizontalAdvance(text)
        painter.end()

        width = max(BUBBLE.min_width, text_width + BUBBLE.horizontal_padding)
        height = BUBBLE.height
        self.resize(int(width), int(height + BUBBLE.tail_height))
        self.update()
        self.show()
        self.hide_timer.start(duration_ms)

    def paintEvent(self, event):
        # 绘制圆角气泡主体和下方尾巴。
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        body_rect = QRect(0, 0, self.width(), self.height() - 10)

        path = QPainterPath()
        path.addRoundedRect(body_rect, BUBBLE.corner_radius, BUBBLE.corner_radius)
        tail_cx = self.width() / 2
        path.moveTo(tail_cx - 8, body_rect.bottom())
        path.lineTo(tail_cx, self.height())
        path.lineTo(tail_cx + 8, body_rect.bottom())
        path.closeSubpath()

        painter.setBrush(QColor(245, 230, 255, 240))
        painter.setPen(QPen(QColor(180, 130, 220), 1))
        painter.drawPath(path)

        painter.setPen(QColor(80, 50, 100))
        painter.setFont(self.font)
        painter.drawText(body_rect, Qt.AlignmentFlag.AlignCenter, self.text)
        painter.end()
