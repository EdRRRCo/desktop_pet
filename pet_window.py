import ctypes
import random
from pathlib import Path

from PySide6.QtCore import Qt, QPoint, QTimer, QElapsedTimer
from PySide6.QtGui import QPixmap, QPainter, QColor, QAction, QCursor, QImage, QTransform
from PySide6.QtWidgets import QApplication, QWidget, QMenu

from config import ANIMATION, BEHAVIOR, BUBBLE, LINES, RESOURCE, UI, WINDOW
from ui.speech_bubble import SpeechBubble
from ui.tray import setup_tray


class PetWindow(QWidget):
    """桌面宠物主窗口，负责状态、动画、交互和绘制。"""

    def __init__(self):
        super().__init__()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        # 加载不同状态的序列帧，并生成朝左走路帧。
        base_dir = Path(__file__).resolve().parent
        self.idle_frames = self._load_frames(base_dir / RESOURCE.idle_frames)
        self.walk_frames_right = self._load_frames(base_dir / RESOURCE.walk_frames)
        self.sleep_frames = self._load_frames(base_dir / RESOURCE.sleep_frames)

        # 新增：加载普通点击和生气帧
        self.clicked_frames = self._load_frames(base_dir / RESOURCE.clicked_frames)
        self.angry_frames = self._load_frames(base_dir / RESOURCE.angry_frames)

        self.walk_frames_left = [
            pixmap.transformed(QTransform().scale(-1, 1))
            for pixmap in self.walk_frames_right
        ]
        self._facing_right = True

        # 静态图作为帧资源缺失时的兜底显示。
        self.default_pixmap = QPixmap(str(base_dir / RESOURCE.default_image))
        if not self.default_pixmap.isNull():
            self.default_pixmap = self.default_pixmap.scaledToHeight(
                ANIMATION.display_height,
                Qt.TransformationMode.FastTransformation,
            )

        if self.idle_frames:
            self.pixmap = self.idle_frames[0]
        elif not self.default_pixmap.isNull():
            self.pixmap = self.default_pixmap
        else:
            self.pixmap = None
            self._icon_pixmap = QPixmap(WINDOW.tray_icon_size, WINDOW.tray_icon_size)
            self.resize(WINDOW.fallback_size, WINDOW.fallback_size)
            self._frame_image = QImage(
                self.size(),
                QImage.Format.Format_ARGB32_Premultiplied,
            )
            self._frame_image.fill(0)

        if self.pixmap:
            self.pad = WINDOW.frame_padding
            self.resize(
                self.pixmap.width() + 2 * self.pad,
                self.pixmap.height() + 2 * self.pad,
            )
            self._frame_image = QImage(
                self.size(),
                QImage.Format.Format_ARGB32_Premultiplied,
            )
            self._frame_image.fill(0)
            self._icon_pixmap = self.pixmap

        self.current_frame = 0
        self.frame_time = 0.0
        self.current_fps = ANIMATION.idle_fps

        # 气泡窗口和随机闲置台词。
        self.bubble = SpeechBubble()
        self._bubble_timer = QTimer(self)
        self._bubble_timer.timeout.connect(self._random_idle_bubble)
        self._bubble_timer.start(
            random.randint(
                BUBBLE.idle_interval_min_ms,
                BUBBLE.idle_interval_max_ms,
            )
        )

        # 初始位置、地板高度和状态计时。
        self._taskbar_floor_y = self._compute_taskbar_floor_y()
        self._floor_y = self._taskbar_floor_y
        self._anchor_x = 0

        screen = QApplication.primaryScreen().availableGeometry()
        if self.pixmap:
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

        self._state = "idle"
        self._state_time = 0.0
        self._last_interaction = 0.0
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

        self._was_sleeping_on_press = False
        self._drag_offset = QPoint()
        self._press_pos = None
        self._moved = False
        self._dragging = False

        # 连击判定变量
        self._click_combo = 0
        self._last_click_time = 0.0

        # 主动画定时器和鼠标穿透轮询定时器。
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self._timer.start(ANIMATION.main_tick_interval_ms)

        self._hwnd = int(self.winId())
        self._transparent = None
        self._poll_timer = QTimer(self)
        self._poll_timer.timeout.connect(self._poll_mouse)
        self._poll_timer.start(ANIMATION.mouse_poll_interval_ms)

        setup_tray(self)

    # ================= 资源加载 =================
    def _load_frames(self, folder_path):
        frames = []
        if not folder_path.is_dir():
            return frames

        numbered_frames = []
        for frame_path in folder_path.glob("*.png"):
            try:
                frame_number = int(frame_path.stem)
            except ValueError:
                continue
            numbered_frames.append((frame_number, frame_path))

        for _, frame_path in sorted(numbered_frames):
            pixmap = QPixmap(str(frame_path))
            if not pixmap.isNull():
                pixmap = pixmap.scaledToHeight(
                    ANIMATION.display_height,
                    Qt.TransformationMode.FastTransformation,
                )
                frames.append(pixmap)
        return frames

    def _compute_taskbar_floor_y(self):
        screen = QApplication.primaryScreen().availableGeometry()
        if self.pixmap is None:
            return screen.bottom() + 1 - self.height()
        return screen.bottom() + 1 - (self.pad + self.pixmap.height())

    # ================= 气泡逻辑 =================
    def say(self, text, duration=BUBBLE.duration_ms):
        if self.isVisible() and text:
            self.bubble.show_text(text, duration)
            self._update_bubble_pos()

    def _random_idle_bubble(self):
        if self._state == "idle" and self.isVisible():
            self.say(random.choice(LINES["idle"]))
        self._bubble_timer.start(
            random.randint(
                BUBBLE.idle_interval_min_ms,
                BUBBLE.idle_interval_max_ms,
            )
        )

    def _update_bubble_pos(self):
        if self.bubble.isVisible():
            bx = self.x() + (self.width() - self.bubble.width()) // 2
            by = self.y() + self.pad - self.bubble.height() + 10
            self.bubble.move(int(bx), int(by))

    def moveEvent(self, event):
        super().moveEvent(event)
        self._update_bubble_pos()

    # ================= 显隐控制 =================
    def _toggle_visibility(self):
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

    # ================= 状态机 =================
    def _enter_state(self, state, now):
        if state == self._state:
            return

        self._state = state
        self._state_time = 0.0
        self.current_frame = 0
        self.frame_time = 0.0

        if state == "idle":
            self.current_fps = ANIMATION.idle_fps
            self._next_walk = now + random.uniform(
                BEHAVIOR.next_walk_min_seconds,
                BEHAVIOR.next_walk_max_seconds,
            )
        elif state == "walk":
            self.current_fps = ANIMATION.walk_fps
            self._start_walk(now)
        elif state == "sleep":
            self.current_fps = ANIMATION.sleep_fps
            self.say(random.choice(LINES["sleep"]), BUBBLE.sleep_duration_ms)
        elif state == "dragged":
            self.current_fps = ANIMATION.dragged_fps
            self._fall_start_y = None
        elif state == "clicked":
            self.current_fps = ANIMATION.clicked_fps
            if self._was_sleeping_on_press:
                self.say(random.choice(LINES["wakeup"]))
            else:
                self.say(random.choice(LINES["clicked"]))
            self._was_sleeping_on_press = False
        elif state == "angry":
            self.current_fps = ANIMATION.angry_fps
            self.say(random.choice(LINES["angry"]), BUBBLE.duration_ms)

    def _update_state(self, now, dt):
        self._state_time += dt
        if self._state == "idle":
            if now - self._last_interaction > BEHAVIOR.sleep_after_seconds:
                self._enter_state("sleep", now)
            elif now >= self._next_walk and self._fall_start_y is None:
                self._enter_state("walk", now)
        elif self._state == "walk":
            self._update_walk(dt, now)
        elif self._state == "clicked":
            if self._state_time > ANIMATION.clicked_duration_seconds:
                self._enter_state("idle", now)
        elif self._state == "angry":
            if self._state_time > ANIMATION.angry_duration_seconds:
                self._enter_state("idle", now)
        elif self._state == "sleep":
            if self._state_time > BEHAVIOR.sleep_duration_seconds:
                self._enter_state("idle", now)
                self.say(random.choice(LINES["self_wakeup"]))
                self._last_interaction = now

    # ================= 行走逻辑 =================
    def _start_walk(self, now):
        self._walk_start_pos = QPoint(self.x(), self._floor_y)
        screen = QApplication.primaryScreen().availableGeometry()
        if self.pixmap:
            screen_min_x = screen.left() - self.pad
            screen_max_x = screen.right() + 1 - self.pad - self.pixmap.width()
        else:
            screen_min_x = screen.left()
            screen_max_x = screen.right() - self.width() + 1

        min_x = max(screen_min_x, int(self._anchor_x - BEHAVIOR.walk_range))
        max_x = min(screen_max_x, int(self._anchor_x + BEHAVIOR.walk_range))

        if max_x <= min_x:
            self._enter_state("idle", now)
            return

        current_x = self.x()
        target_x = None
        for _ in range(BEHAVIOR.walk_max_attempts):
            tx = random.randint(min_x, max_x)
            if abs(tx - current_x) >= BEHAVIOR.walk_min_distance:
                target_x = tx
                break

        if target_x is None:
            target_x = random.randint(min_x, max_x)

        self._facing_right = target_x >= current_x
        self._walk_target = QPoint(target_x, self._floor_y)
        self._walk_progress = 0.0
        self.move(self._walk_start_pos)

    def _update_walk(self, dt, now):
        if (
            self._walk_target is None
            or self._walk_start_pos is None
            or self._state_time > BEHAVIOR.walk_timeout_seconds
        ):
            self._enter_state("idle", now)
            return

        dx = self._walk_target.x() - self._walk_start_pos.x()
        dist = abs(dx)
        if dist < 1:
            self._enter_state("idle", now)
            return

        self._walk_progress += (BEHAVIOR.walk_speed * dt) / dist
        if self._walk_progress >= 1.0:
            self.move(self._walk_target.x(), self._floor_y)
            self._enter_state("idle", now)
        else:
            new_x = int(self._walk_start_pos.x() + dx * self._walk_progress)
            self.move(new_x, self._floor_y)

    # ================= 下落与吸附 =================
    def _update_fall(self, dt):
        if self._fall_start_y is None or self._dragging:
            return

        self._fall_t += dt
        progress = min(self._fall_t / self._fall_duration, 1.0)
        ease = 1.0 - (1.0 - progress) * (1.0 - progress)
        y = int(
            self._fall_start_y
            + (self._floor_y - self._fall_start_y) * ease
        )
        self.move(self.x(), y)

        if progress >= 1.0:
            self.move(self.x(), self._floor_y)
            self._fall_start_y = None

    def _start_fall(self):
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

    def _handle_drop(self):
        screen = QApplication.primaryScreen().availableGeometry()
        if self.pixmap:
            screen_min_x = screen.left() - self.pad
            screen_max_x = screen.right() + 1 - self.pad - self.pixmap.width()
        else:
            screen_min_x = screen.left()
            screen_max_x = screen.right() - self.width() + 1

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

    # ================= 每帧更新与渲染 =================
    def _tick(self):
        now_ms = self._clock.elapsed()
        dt = (now_ms - self._last_ms) / 1000.0
        self._last_ms = now_ms
        dt = min(dt, ANIMATION.max_tick_delta_seconds)
        self._t += dt
        now = self._t

        # 根据状态和朝向选择当前帧序列。
        current_frames = []
        if self._state == "walk":
            if self.walk_frames_right:
                current_frames = (
                    self.walk_frames_right
                    if self._facing_right
                    else self.walk_frames_left
                )
            else:
                current_frames = self.idle_frames
        elif self._state == "sleep":
            if self.sleep_frames:
                current_frames = self.sleep_frames
            else:
                current_frames = self.idle_frames
        elif self._state == "angry":
            if self.angry_frames:
                current_frames = self.angry_frames
            else:
                current_frames = self.idle_frames
        elif self._state == "clicked":
            if self.clicked_frames:
                current_frames = self.clicked_frames
            else:
                current_frames = self.idle_frames
        else:
            current_frames = self.idle_frames

        # 按状态帧率推进序列帧。
        if len(current_frames) > 1:
            self.frame_time += dt
            frame_duration = 1.0 / self.current_fps
            if self.frame_time >= frame_duration:
                self.frame_time -= frame_duration
                self.current_frame = (
                    self.current_frame + 1
                ) % len(current_frames)
        else:
            self.current_frame = 0

        self._update_fall(dt)
        self._update_state(now, dt)
        self._render_frame(current_frames)
        self.update()

    # ================= 绘制 =================
    def _render_frame(self, current_frames):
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

        # 局部居中绘制，避免序列帧尺寸变化时窗口位置抖动。
        width = current_pix.width()
        height = current_pix.height()
        y_offset = ANIMATION.dragged_y_offset if self._state == "dragged" else 0

        draw_x = (
            int(self.pad + (self.pixmap.width() - width) / 2)
            if self.pixmap
            else self.pad
        )
        draw_y = int(self.pad + (self.pixmap.height() - height)) + y_offset
        painter.drawPixmap(draw_x, draw_y, current_pix)
        painter.end()

    def paintEvent(self, event):
        painter = QPainter(self)
        if self.pixmap is None:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setBrush(QColor(80, 160, 255))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(self.rect().adjusted(10, 10, -10, -10))
            return
        painter.drawImage(0, 0, self._frame_image)

    # ================= 鼠标穿透 =================
    def _poll_mouse(self):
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

    def _set_click_through(self, enabled):
        try:
            GWL_EXSTYLE = -20
            WS_EX_TRANSPARENT = 0x20
            style = ctypes.windll.user32.GetWindowLongW(
                self._hwnd,
                GWL_EXSTYLE,
            )
            if enabled:
                style |= WS_EX_TRANSPARENT
            else:
                style &= ~WS_EX_TRANSPARENT
            ctypes.windll.user32.SetWindowLongW(
                self._hwnd,
                GWL_EXSTYLE,
                style,
            )
        except Exception as error:
            print("设置穿透失败:", error)

    # ================= 鼠标交互 =================
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._last_interaction = self._t
            self._was_sleeping_on_press = self._state == "sleep"
            if self._state == "sleep":
                self._enter_state("idle", self._t)

            self._drag_offset = (
                event.globalPosition().toPoint()
                - self.frameGeometry().topLeft()
            )
            self._press_pos = event.globalPosition().toPoint()
            self._moved = False
            self._dragging = True
            self._set_click_through(False)
            self._enter_state("dragged", self._t)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._last_interaction = self._t
            current = event.globalPosition().toPoint()
            if self._press_pos is not None:
                if (
                    current - self._press_pos
                ).manhattanLength() > ANIMATION.drag_threshold_px:
                    self._moved = True
            self.move(current - self._drag_offset)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._last_interaction = self._t
            self._press_pos = None
            self._dragging = False
            self._transparent = None
            self._handle_drop()

            if not self._moved:
                # 睡眠被戳醒的情况不参与连击判定
                if self._was_sleeping_on_press:
                    self._click_combo = 1
                    self._last_click_time = self._t
                    self._enter_state("clicked", self._t)
                else:
                    # 连击判定
                    if self._t - self._last_click_time < BEHAVIOR.combo_interval_seconds:
                        self._click_combo += 1
                    else:
                        self._click_combo = 1
                    self._last_click_time = self._t

                    # 连续点击 3 次及以上触发生气
                    if self._click_combo >= 3:
                        self._enter_state("angry", self._t)
                        self._click_combo = 0  # 触发后重置连击，防止一直生气
                    else:
                        self._enter_state("clicked", self._t)
            else:
                self._click_combo = 0  # 拖动后重置连击
                self._enter_state("idle", self._t)

    def contextMenuEvent(self, event):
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

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            QApplication.instance().quit()
        else:
            super().keyPressEvent(event)