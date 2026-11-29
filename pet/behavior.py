"""宠物行为逻辑：走动、下落吸附与跳跃反馈（``BehaviorMixin``）。"""

from __future__ import annotations

import random

from PySide6.QtCore import QElapsedTimer, QPoint
from PySide6.QtWidgets import QApplication

from config import ANIMATION, BEHAVIOR, WINDOW
from pet.states import PetState


class BehaviorMixin:
    """负责位置相关的行为：走动、下落、吸附到任务栏以及点击跳跃。

    依赖 ``self.pixmap``、``self.pad``（来自动画模块）与
    ``self._enter_state``（来自状态机）。
    """

    # ---- 初始化 -----------------------------------------------------------
    def _init_behavior(self) -> None:
        self._taskbar_floor_y = self._compute_taskbar_floor_y()
        self._floor_y = self._taskbar_floor_y
        self._anchor_x = 0

        screen = QApplication.primaryScreen().availableGeometry()
        if self.pixmap is not None:
            start_x = (
                screen.right()
                + 1
                - self.pad
                - self.pixmap.width()
                - WINDOW.initial_right_offset
            )
        else:
            start_x = (
                screen.right()
                - self.width()
                + 1
                - WINDOW.initial_right_offset
            )
        self.move(start_x, self._floor_y)
        self._anchor_x = start_x

        self._t = 0.0
        self._clock = QElapsedTimer()
        self._clock.start()
        self._last_ms = 0

        self._next_walk = random.uniform(
            BEHAVIOR.next_walk_min_seconds,
            BEHAVIOR.next_walk_max_seconds,
        )
        self._walk_start_pos = None
        self._walk_target = None
        self._walk_progress = 0.0

        self._fall_start_y = None
        self._fall_t = 0.0
        self._fall_duration = BEHAVIOR.fall_duration_default

        self._jump_t = None
        self._jump_y = 0

    def _compute_taskbar_floor_y(self) -> int:
        """计算宠物站立在任务栏上方的 y 坐标。"""
        screen = QApplication.primaryScreen().availableGeometry()
        if self.pixmap is None:
            return screen.bottom() + 1 - self.height()
        return screen.bottom() + 1 - (self.pad + self.pixmap.height())

    # ---- 走动 -------------------------------------------------------------
    def _start_walk(self, now: float) -> None:
        """在锚点附近随机挑选一个行走目标，并开始走动。"""
        self._walk_start_pos = QPoint(self.x(), self._floor_y)
        screen_min_x, screen_max_x = self._screen_x_bounds()

        min_x = max(screen_min_x, int(self._anchor_x - BEHAVIOR.walk_range))
        max_x = min(screen_max_x, int(self._anchor_x + BEHAVIOR.walk_range))

        if max_x <= min_x:
            self._enter_state(PetState.IDLE, now)
            return

        current_x = self.x()
        target_x = None
        for _ in range(BEHAVIOR.walk_max_attempts):
            candidate = random.randint(min_x, max_x)
            if abs(candidate - current_x) >= BEHAVIOR.walk_min_distance:
                target_x = candidate
                break

        if target_x is None:
            target_x = random.randint(min_x, max_x)

        self._facing_right = target_x >= current_x
        self._walk_target = QPoint(target_x, self._floor_y)
        self._walk_progress = 0.0
        self.move(self._walk_start_pos)

    def _update_walk(self, dt: float, now: float) -> None:
        """按速度推进行走位置，到达或超时后回到 idle。"""
        if (
            self._walk_target is None
            or self._walk_start_pos is None
            or self._state_time > BEHAVIOR.walk_timeout_seconds
        ):
            self._enter_state(PetState.IDLE, now)
            return

        dx = self._walk_target.x() - self._walk_start_pos.x()
        dist = abs(dx)
        if dist < 1:
            self._enter_state(PetState.IDLE, now)
            return

        self._walk_progress += (BEHAVIOR.walk_speed * dt) / dist
        if self._walk_progress >= 1.0:
            self.move(self._walk_target.x(), self._floor_y)
            self._enter_state(PetState.IDLE, now)
        else:
            new_x = int(self._walk_start_pos.x() + dx * self._walk_progress)
            self.move(new_x, self._floor_y)

    # ---- 下落与吸附 -------------------------------------------------------
    def _update_fall(self, dt: float) -> None:
        """以缓动曲线把宠物落回地面。"""
        if self._fall_start_y is None or self._dragging:
            return

        self._fall_t += dt
        progress = min(self._fall_t / self._fall_duration, 1.0)
        ease = 1.0 - (1.0 - progress) * (1.0 - progress)
        y = int(self._fall_start_y + (self._floor_y - self._fall_start_y) * ease)
        self.move(self.x(), y)

        if progress >= 1.0:
            self.move(self.x(), self._floor_y)
            self._fall_start_y = None

    def _start_fall(self) -> None:
        """根据当前位置距地面的距离启动下落。"""
        if self.y() == self._floor_y:
            self._fall_start_y = None
            return

        self._fall_start_y = self.y()
        self._fall_t = 0.0
        dist = abs(self._floor_y - self._fall_start_y)
        self._fall_duration = max(
            BEHAVIOR.fall_duration_min,
            min(dist / BEHAVIOR.fall_speed, BEHAVIOR.fall_duration_max),
        )

    def _handle_drop(self) -> None:
        """拖拽松手后：夹紧横向范围、决定是否吸附回地面并开始下落。"""
        screen = QApplication.primaryScreen().availableGeometry()
        screen_min_x, screen_max_x = self._screen_x_bounds()
        new_x = max(screen_min_x, min(self.x(), screen_max_x))
        self.move(new_x, self.y())

        if self.pixmap is None:
            self._floor_y = self._taskbar_floor_y
        else:
            current_bottom = self.y() + self.pad + self.pixmap.height()
            taskbar_top = self._taskbar_floor_y + self.pad + self.pixmap.height()
            gap = taskbar_top - current_bottom

            if gap < 0 or gap <= BEHAVIOR.snap_distance:
                self._floor_y = self._taskbar_floor_y
            else:
                self._floor_y = max(self.y(), screen.top())

        self._anchor_x = self.x()
        self._start_fall()

    def _screen_x_bounds(self) -> tuple[int, int]:
        """返回宠物中心可在屏幕内横向移动的 x 范围。"""
        screen = QApplication.primaryScreen().availableGeometry()
        if self.pixmap is not None:
            min_x = screen.left() - self.pad
            max_x = screen.right() + 1 - self.pad - self.pixmap.width()
        else:
            min_x = screen.left()
            max_x = screen.right() - self.width() + 1
        return min_x, max_x

    # ---- 跳跃 -------------------------------------------------------------
    def _update_jump(self, now: float) -> None:
        """计算点击反馈的跳跃 y 偏移（抛物线）。"""
        self._jump_y = 0
        if self._jump_t is None:
            return

        progress = (now - self._jump_t) / ANIMATION.jump_duration_seconds
        if progress >= 1.0:
            self._jump_t = None
        else:
            self._jump_y = int(
                -ANIMATION.jump_height_px * 4 * progress * (1 - progress)
            )
