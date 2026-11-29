"""宠物状态机（``StateMachineMixin``）。"""

from __future__ import annotations

import random

from config import ANIMATION, BEHAVIOR, BUBBLE, DRINKING_LINE, LINES
from pet.states import PetState


class StateMachineMixin:
    """负责状态的切换与按时间推进状态。

    依赖 ``self._start_walk``、``self.say`` 等由其他 mixin 或主窗口提供的方法。
    """

    # ---- 初始化 -----------------------------------------------------------
    def _init_state(self) -> None:
        self._state = PetState.IDLE
        self._state_time = 0.0

    # ---- 状态切换 ---------------------------------------------------------
    def _enter_state(self, state: PetState, now: float) -> None:
        """切换到指定状态，重置帧与计时，并触发状态入口副作用。"""
        if state is self._state:
            return

        self._state = state
        self._state_time = 0.0
        self.current_frame = 0
        self.frame_time = 0.0

        if state is PetState.IDLE:
            self.current_fps = ANIMATION.idle_fps
            self._next_walk = now + random.uniform(
                BEHAVIOR.next_walk_min_seconds,
                BEHAVIOR.next_walk_max_seconds,
            )
        elif state is PetState.WALK:
            self.current_fps = ANIMATION.walk_fps
            self._start_walk(now)
        elif state is PetState.SLEEP:
            self.current_fps = ANIMATION.sleep_fps
            self.say(random.choice(LINES["sleep"]), BUBBLE.sleep_duration_ms)
        elif state is PetState.DRAGGED:
            self.current_fps = ANIMATION.dragged_fps
            self._fall_start_y = None
            self._is_dragging_fast = False
            self._jump_t = None  # 拖拽时打断跳跃
        elif state is PetState.CLICKED:
            self.current_fps = ANIMATION.clicked_fps
            if self._was_sleeping_on_press:
                self.say(random.choice(LINES["wakeup"]))
            else:
                self.say(random.choice(LINES["clicked"]))
            self._was_sleeping_on_press = False
        elif state is PetState.ANGRY:
            self.current_fps = ANIMATION.angry_fps
            self.say(random.choice(LINES["angry"]), BUBBLE.duration_ms)
        elif state is PetState.DRINKING:
            self.current_fps = ANIMATION.drinking_fps
            self.say(DRINKING_LINE, BUBBLE.duration_ms)

    # ---- 状态推进 ---------------------------------------------------------
    def _update_state(self, now: float, dt: float) -> None:
        """按当前状态推进计时，并在满足条件时切换状态。"""
        self._state_time += dt

        if self._state is PetState.IDLE:
            if now - self._last_interaction > BEHAVIOR.sleep_after_seconds:
                self._enter_state(PetState.SLEEP, now)
            elif now >= self._next_walk and self._fall_start_y is None:
                self._enter_state(PetState.WALK, now)
        elif self._state is PetState.WALK:
            self._update_walk(dt, now)
        elif self._state is PetState.CLICKED:
            if self._state_time > ANIMATION.clicked_duration_seconds:
                self._enter_state(PetState.IDLE, now)
        elif self._state is PetState.ANGRY:
            if self._state_time > ANIMATION.angry_duration_seconds:
                self._enter_state(PetState.IDLE, now)
        elif self._state is PetState.DRINKING:
            if self._state_time > ANIMATION.drinking_duration_seconds:
                self._enter_state(PetState.IDLE, now)
        elif self._state is PetState.SLEEP:
            if self._state_time > BEHAVIOR.sleep_duration_seconds:
                self._enter_state(PetState.IDLE, now)
                self.say(random.choice(LINES["self_wakeup"]))
                self._last_interaction = now
