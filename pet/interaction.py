"""鼠标与键盘交互：拖拽、点击连击、右键菜单（``InteractionMixin``）。"""

from __future__ import annotations

import random

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QMenu

from config import ANIMATION, BEHAVIOR, BUBBLE, LINES, UI
from pet.states import PetState


class InteractionMixin:
    """负责鼠标拖拽、点击/连击判定，以及右键菜单和键盘退出。

    依赖 ``self._enter_state``、``self._handle_drop``、``self.say`` 等
    由其他模块提供的方法。
    """

    # ---- 初始化 -----------------------------------------------------------
    def _init_interaction(self) -> None:
        self._last_interaction = 0.0
        self._was_sleeping_on_press = False

        self._drag_offset = QPoint()
        self._press_pos = None
        self._moved = False
        self._dragging = False

        self._click_combo = 0
        self._last_click_time = 0.0

        self._is_dragging_fast = False
        self._last_drag_pos = QPoint()
        self._last_drag_time = 0.0

    # ---- 鼠标按下 ---------------------------------------------------------
    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return

        self._last_interaction = self._t
        self._was_sleeping_on_press = self._state is PetState.SLEEP
        if self._state is PetState.SLEEP:
            self._enter_state(PetState.IDLE, self._t)

        self._drag_offset = (
            event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        )
        self._press_pos = event.globalPosition().toPoint()

        # 初始化拖拽速度监控。
        self._last_drag_pos = event.globalPosition().toPoint()
        self._last_drag_time = self._t
        self._is_dragging_fast = False

        self._moved = False
        self._dragging = True
        self._set_click_through(False)

    # ---- 鼠标移动 ---------------------------------------------------------
    def mouseMoveEvent(self, event) -> None:
        if not event.buttons() & Qt.MouseButton.LeftButton:
            return

        self._last_interaction = self._t
        current = event.globalPosition().toPoint()

        # 位移超过阈值才真正进入拖拽状态，播放拖拽动画。
        if self._press_pos is not None:
            distance = (current - self._press_pos).manhattanLength()
            if distance > ANIMATION.drag_threshold_px and not self._moved:
                self._moved = True
                self._jump_t = None  # 打断进行中的跳跃
                self._enter_state(PetState.DRAGGED, self._t)

        # 根据移动速度在普通拖拽与快速拖拽间切换。
        dt = self._t - self._last_drag_time
        if dt > 0:
            dist = (current - self._last_drag_pos).manhattanLength()
            speed = dist / dt
            if speed > ANIMATION.drag_fast_speed_threshold:
                self._is_dragging_fast = True
            elif speed < ANIMATION.drag_fast_speed_threshold * 0.5:
                self._is_dragging_fast = False

        self._last_drag_pos = current
        self._last_drag_time = self._t

        self.move(current - self._drag_offset)

    # ---- 鼠标释放 ---------------------------------------------------------
    def mouseReleaseEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return

        self._last_interaction = self._t
        self._press_pos = None
        self._dragging = False
        self._transparent = None
        self._is_dragging_fast = False
        self._handle_drop()

        if self._moved:
            # 拖动松手后重置连击，回到 idle。
            self._click_combo = 0
            self._enter_state(PetState.IDLE, self._t)
        else:
            self._handle_click()

    def _handle_click(self) -> None:
        """处理一次点击，区分唤醒、快速连击、普通连击与全新点击。"""
        # 睡眠被戳醒不参与连击判定。
        if self._was_sleeping_on_press:
            self._click_combo = 1
            self._last_click_time = self._t
            self._jump_t = self._t
            self._enter_state(PetState.CLICKED, self._t)
            return

        dt = self._t - self._last_click_time

        if dt < BEHAVIOR.fast_combo_threshold:
            # 快速连击（如快速双击）：不判断次数，直接生气。
            self._click_combo = 0
            self._jump_t = self._t
            self._refresh_angry()
        elif dt < BEHAVIOR.combo_interval_seconds:
            # 普通连击：累计次数，超过 3 次生气。
            self._click_combo += 1
            self._jump_t = self._t
            if self._click_combo > 3:
                self._refresh_angry()
            else:
                self._enter_state(PetState.CLICKED, self._t)
        else:
            # 间隔超时：重置为全新第 1 次点击。
            self._click_combo = 1
            self._jump_t = self._t
            self._enter_state(PetState.CLICKED, self._t)

        self._last_click_time = self._t

    def _refresh_angry(self) -> None:
        """进入生气状态；若已在生气则刷新生气动画。"""
        if self._state is PetState.ANGRY:
            self._state_time = 0.0
            self.current_frame = 0
            self.frame_time = 0.0
            self.say(random.choice(LINES["angry"]), BUBBLE.duration_ms)
        else:
            self._enter_state(PetState.ANGRY, self._t)

    # ---- 右键菜单 ---------------------------------------------------------
    def contextMenuEvent(self, event) -> None:
        self._last_interaction = self._t

        menu = QMenu(self)
        toggle_action = QAction(UI.hide_label, self)
        toggle_action.triggered.connect(self._toggle_visibility)
        menu.addAction(toggle_action)
        menu.addSeparator()
        quit_action = QAction(UI.quit_label, self)
        quit_action.triggered.connect(QApplication.instance().quit)
        menu.addAction(quit_action)
        menu.exec(event.globalPos())

    # ---- 键盘 -------------------------------------------------------------
    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            QApplication.instance().quit()
        else:
            super().keyPressEvent(event)
