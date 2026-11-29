"""帧渲染与鼠标穿透（``RenderingMixin``）。"""

from __future__ import annotations

import ctypes

from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor, QColor, QPainter

from config import ANIMATION, WINDOW
from pet.states import PetState


class RenderingMixin:
    """负责把当前帧绘制到窗口，并根据鼠标位置切换窗口穿透。

    依赖 ``self.pixmap``、``self.pad``、``self._frame_image``（动画模块）
    与 ``self._dragging``、``self._jump_y`` 等运行时状态。
    """

    # ---- 初始化 -----------------------------------------------------------
    def _init_rendering(self) -> None:
        self._hwnd = int(self.winId())
        self._transparent = None

    # ---- 帧渲染 -----------------------------------------------------------
    def _render_frame(self, current_frames: list) -> None:
        """把当前序列帧居中绘制到帧缓冲区。"""
        if self.pixmap is None and not current_frames:
            return

        self._frame_image.fill(0)
        painter = QPainter(self._frame_image)

        if current_frames and self.current_frame < len(current_frames):
            current_pix = current_frames[self.current_frame]
        else:
            current_pix = self.pixmap

        if current_pix is None:
            painter.end()
            return

        width = current_pix.width()
        height = current_pix.height()

        # 拖拽时的悬空偏移，其余状态贴底。
        y_offset = (
            ANIMATION.dragged_y_offset
            if self._state is PetState.DRAGGED
            else 0
        )

        # 局部居中绘制，避免序列帧尺寸变化导致窗口位置抖动。
        draw_x = (
            int(self.pad + (self.pixmap.width() - width) / 2)
            if self.pixmap is not None
            else self.pad
        )
        draw_y = (
            int(self.pad + (self.pixmap.height() - height))
            + y_offset
            + self._jump_y
        )
        painter.drawPixmap(draw_x, draw_y, current_pix)
        painter.end()

    def paintEvent(self, event) -> None:
        """绘制宠物；无图片资源时画一个占位圆。"""
        painter = QPainter(self)
        if self.pixmap is None:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setBrush(QColor(WINDOW.fallback_color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(self.rect().adjusted(10, 10, -10, -10))
            return
        painter.drawImage(0, 0, self._frame_image)

    # ---- 鼠标穿透 ---------------------------------------------------------
    def _poll_mouse(self) -> None:
        """根据鼠标是否落在宠物像素上，动态切换窗口鼠标穿透。"""
        if self.pixmap is None:
            return

        if self._dragging:
            want_transparent = False
        else:
            local = self.mapFromGlobal(QCursor.pos())
            on_pet = False
            if (
                0 <= local.x() < self._frame_image.width()
                and 0 <= local.y() < self._frame_image.height()
            ):
                on_pet = (
                    self._frame_image.pixelColor(local).alpha()
                    > WINDOW.hit_alpha_threshold
                )
            want_transparent = not on_pet

        if want_transparent != self._transparent:
            self._transparent = want_transparent
            self._set_click_through(want_transparent)

    def _set_click_through(self, enabled: bool) -> None:
        """通过 Windows API 设置窗口的 ``WS_EX_TRANSPARENT`` 样式。"""
        try:
            gwl_exstyle = -20
            ws_ex_transparent = 0x20
            style = ctypes.windll.user32.GetWindowLongW(self._hwnd, gwl_exstyle)
            if enabled:
                style |= ws_ex_transparent
            else:
                style &= ~ws_ex_transparent
            ctypes.windll.user32.SetWindowLongW(self._hwnd, gwl_exstyle, style)
        except Exception as error:  # pragma: no cover - 取决于平台 API
            print(f"设置鼠标穿透失败: {error}")
