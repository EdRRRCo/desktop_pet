"""无边框、置顶且鼠标穿透的文字气泡窗口。"""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from config import BUBBLE

# 气泡配色。
_FILL_COLOR = QColor(245, 230, 255, 240)
_BORDER_COLOR = QColor(180, 130, 220)
_TEXT_COLOR = QColor(80, 50, 100)


class SpeechBubble(QWidget):
    """显示宠物台词的气泡，鼠标可穿透。"""

    def __init__(self) -> None:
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

    def show_text(self, text: str, duration_ms: int | None = None) -> None:
        """按文字长度动态调整气泡宽度并显示。"""
        if duration_ms is None:
            duration_ms = BUBBLE.duration_ms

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

    def paintEvent(self, event) -> None:
        """绘制圆角气泡主体与连通的三角形尾巴。"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        width = float(self.width())
        height = float(self.height())
        radius = float(BUBBLE.corner_radius)
        body_bottom = height - BUBBLE.tail_height  # 主体底边 y
        tail_cx = width / 2
        tail_hw = float(BUBBLE.tail_half_width)

        # 用单一连续路径绘制「主体 + 尾巴」，保证两者连通、无接缝线。
        path = QPainterPath()
        path.moveTo(radius, 0)                                    # 左上角
        path.lineTo(width - radius, 0)                            # 顶部直线
        path.quadTo(width, 0, width, radius)                      # 右上圆角
        path.lineTo(width, body_bottom - radius)                  # 右侧直线
        path.quadTo(width, body_bottom, width - radius, body_bottom)  # 右下圆角
        path.lineTo(tail_cx + tail_hw, body_bottom)               # 底边到尾巴右
        path.lineTo(tail_cx, height)                              # 尾巴尖端
        path.lineTo(tail_cx - tail_hw, body_bottom)               # 尾巴左
        path.lineTo(radius, body_bottom)                          # 底边到左下
        path.quadTo(0, body_bottom, 0, body_bottom - radius)      # 左下圆角
        path.lineTo(0, radius)                                    # 左侧直线
        path.quadTo(0, 0, radius, 0)                              # 左上圆角
        path.closeSubpath()

        painter.setBrush(_FILL_COLOR)
        painter.setPen(QPen(_BORDER_COLOR, 1))
        painter.drawPath(path)

        painter.setPen(_TEXT_COLOR)
        painter.setFont(self.font)
        painter.drawText(
            QRect(0, 0, self.width(), int(body_bottom)),
            Qt.AlignmentFlag.AlignCenter,
            self.text,
        )
        painter.end()
