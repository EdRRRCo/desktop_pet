"""宠物主窗口：组装各 mixin 并驱动主循环。"""

from __future__ import annotations

import random

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QWidget

from config import ANIMATION, BUBBLE, DRINKING_LINE, LINES, UI
from pet.animation import AnimationMixin
from pet.behavior import BehaviorMixin
from pet.interaction import InteractionMixin
from pet.rendering import RenderingMixin
from pet.state_machine import StateMachineMixin
from pet.states import PetState
from ui.speech_bubble import SpeechBubble
from ui.tray import setup_tray


class PetWindow(
    AnimationMixin,
    StateMachineMixin,
    BehaviorMixin,
    InteractionMixin,
    RenderingMixin,
    QWidget,
):
    """桌面宠物主窗口。

    各职责由 mixin 提供：动画（``AnimationMixin``）、状态机
    （``StateMachineMixin``）、行为（``BehaviorMixin``）、交互
    （``InteractionMixin``）与渲染/穿透（``RenderingMixin``）。
    本类负责初始化编排、主循环以及气泡和托盘等 UI 组装。
    """

    def __init__(self) -> None:
        QWidget.__init__(self)

        self._setup_window()
        self._init_animation()
        self._init_behavior()
        self._init_state()
        self._init_interaction()
        self._init_rendering()
        self._init_bubble()
        self._init_timers()
        self._init_tray()

    # ---- 初始化 -----------------------------------------------------------
    def _setup_window(self) -> None:
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def _init_bubble(self) -> None:
        self.bubble = SpeechBubble()
        self._bubble_timer = QTimer(self)
        self._bubble_timer.timeout.connect(self._random_idle_bubble)
        self._bubble_timer.start(
            random.randint(
                BUBBLE.idle_interval_min_ms,
                BUBBLE.idle_interval_max_ms,
            )
        )

    def _init_timers(self) -> None:
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self._timer.start(ANIMATION.main_tick_interval_ms)

        self._poll_timer = QTimer(self)
        self._poll_timer.timeout.connect(self._poll_mouse)
        self._poll_timer.start(ANIMATION.mouse_poll_interval_ms)

    def _init_tray(self) -> None:
        setup_tray(self)

    # ---- 主循环 -----------------------------------------------------------
    def _tick(self) -> None:
        """每帧更新：推进动画、下落、状态机、跳跃与渲染。"""
        now_ms = self._clock.elapsed()
        dt = (now_ms - self._last_ms) / 1000.0
        self._last_ms = now_ms
        dt = min(dt, ANIMATION.max_tick_delta_seconds)
        self._t += dt
        now = self._t

        frames = self._select_frames()
        self._advance_frame(dt, frames)
        self._update_fall(dt)
        self._update_state(now, dt)
        self._update_jump(now)
        self._render_frame(frames)
        self.update()

    # ---- 气泡 -------------------------------------------------------------
    def say(self, text: str, duration: int = BUBBLE.duration_ms) -> None:
        """在气泡中显示台词。"""
        if self.isVisible() and text:
            self.bubble.show_text(text, duration)
            self._update_bubble_pos()

    def _random_idle_bubble(self) -> None:
        """在 idle 状态下随机冒出闲置台词，并重新安排下一次。"""
        if self._state is PetState.IDLE and self.isVisible():
            line = random.choice(LINES["idle"])
            if line == DRINKING_LINE and self.drinking_frames:
                self._enter_state(PetState.DRINKING, self._t)
            else:
                self.say(line)
        self._bubble_timer.start(
            random.randint(
                BUBBLE.idle_interval_min_ms,
                BUBBLE.idle_interval_max_ms,
            )
        )

    def _update_bubble_pos(self) -> None:
        """让气泡跟随宠物窗口并居中于其上方。"""
        if self.bubble.isVisible():
            bx = self.x() + (self.width() - self.bubble.width()) // 2
            by = self.y() + self.pad - self.bubble.height() + BUBBLE.pet_gap
            self.bubble.move(int(bx), int(by))

    def moveEvent(self, event) -> None:
        super().moveEvent(event)
        self._update_bubble_pos()

    # ---- 显隐 -------------------------------------------------------------
    def _toggle_visibility(self) -> None:
        """在隐藏与显示之间切换，并同步暂停/恢复所有定时器。"""
        if self.isVisible():
            self.hide()
            self.bubble.hide()
            self.action_toggle.setText(UI.show_label)
            self._timer.stop()
            self._poll_timer.stop()
            self._bubble_timer.stop()
        else:
            self.show()
            self.action_toggle.setText(UI.hide_label)
            self._timer.start(ANIMATION.main_tick_interval_ms)
            self._poll_timer.start(ANIMATION.mouse_poll_interval_ms)
            self._bubble_timer.start(
                random.randint(
                    BUBBLE.idle_interval_min_ms,
                    BUBBLE.idle_interval_max_ms,
                )
            )
