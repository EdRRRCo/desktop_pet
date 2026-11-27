import ctypes
import math
import random
import sys
import os

from PySide6.QtCore import Qt, QPoint, QTimer, QElapsedTimer, QRect
from PySide6.QtGui import QPixmap, QPainter, QColor, QAction, QCursor, QImage, QIcon, QFont, QPen, QPainterPath
from PySide6.QtWidgets import QApplication, QWidget, QMenu, QSystemTrayIcon


# ================= 气泡窗口 =================
class SpeechBubble(QWidget):
    def __init__(self):
        super().__init__()
        # 置顶、无边框、不占任务栏、鼠标完全穿透
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        self.text = ""
        self.font = QFont("Microsoft YaHei", 10)
        
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.hide)

    def show_text(self, text, duration_ms=3000):
        self.text = text
        # 根据文字长度动态计算宽度
        temp_painter = QPainter()
        temp_painter.setFont(self.font)
        fm = temp_painter.fontMetrics()
        text_w = fm.horizontalAdvance(text)
        
        # 气泡宽高
        w = max(80, text_w + 30)
        h = 40
        self.resize(int(w), int(h + 12)) # 12 是给下方小尾巴留的空间
        
        self.update()
        self.show()
        self.hide_timer.start(duration_ms)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 气泡主体区域
        body_rect = QRect(0, 0, self.width(), self.height() - 10)
        
        # 1. 画带小尾巴的路径
        path = QPainterPath()
        path.addRoundedRect(body_rect, 10, 10)
        
        # 尾巴三角形
        tail_cx = self.width() / 2
        path.moveTo(tail_cx - 8, body_rect.bottom())
        path.lineTo(tail_cx, self.height())
        path.lineTo(tail_cx + 8, body_rect.bottom())
        path.closeSubpath()
        
        # 2. 填充背景和边框
        painter.setBrush(QColor(255, 255, 255, 240))
        painter.setPen(QPen(QColor(200, 200, 200), 1))
        painter.drawPath(path)
        
        # 3. 画文字
        painter.setPen(QColor(50, 50, 50))
        painter.setFont(self.font)
        painter.drawText(body_rect, Qt.AlignmentFlag.AlignCenter, self.text)


# ================= 宠物主窗口 =================
class PetWindow(QWidget):
    SLEEP_AFTER = 60.0
    WALK_SPEED = 80.0
    WALK_MIN_DIST = 50.0
    WALK_MAX_DIST = 110.0
    WALK_RANGE = 150.0
    FALL_SPEED = 1500.0
    SNAP_DISTANCE = 30.0
    HIT_ALPHA_THRESHOLD = 128
    DISPLAY_HEIGHT = 100
    
    # ---------- 台词库 ----------
    LINES = {
        "idle": ["好无聊呀...", "今天干点啥呢？", "发会呆...", "你要工作了吗？", "摸鱼中..."],
        "clicked": ["哎呀！", "别戳啦！", "好痒~", "干嘛？", "戳我干嘛！"],
        "sleep": ["呼呼...", "zzZ...", "困死了..."],
        "wakeup": ["唔...醒了", "别吵我...", "刚梦见好吃的..."]
    }

    def __init__(self):
        super().__init__()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        # 1. 加载图片
        # 获取当前运行环境（不管是源码还是打包后）的绝对路径
        base_dir = os.path.dirname(os.path.abspath(__file__))
        pixmap = QPixmap(os.path.join(base_dir, "pet.png"))
        if pixmap.isNull():
            print("没找到 pet.png，使用占位圆形")
            self.pixmap = None
            self.pad = 0
            self.resize(200, 200)
            self._frame_image = QImage(self.size(), QImage.Format.Format_ARGB32_Premultiplied)
            self._frame_image.fill(0)
            self._icon_pixmap = QPixmap(64, 64) # 空图标
        else:
            self.pixmap = pixmap.scaledToHeight(
                self.DISPLAY_HEIGHT, Qt.TransformationMode.SmoothTransformation
            )
            self.pad = int(max(self.pixmap.width(), self.pixmap.height()) * 0.40)
            self.resize(
                self.pixmap.width() + 2 * self.pad,
                self.pixmap.height() + 2 * self.pad,
            )
            self._frame_image = QImage(self.size(), QImage.Format.Format_ARGB32_Premultiplied)
            self._frame_image.fill(0)
            self._icon_pixmap = self.pixmap

        # 2. 气泡
        self.bubble = SpeechBubble()
        self._bubble_timer = QTimer(self)
        self._bubble_timer.timeout.connect(self._random_idle_bubble)
        self._bubble_timer.start(random.randint(20000, 40000))

        # 3. 地板
        self._taskbar_floor_y = self._compute_taskbar_floor_y()
        self._floor_y = self._taskbar_floor_y
        self._anchor_x = 0

        screen = QApplication.primaryScreen().availableGeometry()
        if self.pixmap:
            start_x = screen.right() + 1 - self.pad - self.pixmap.width() - 20
        else:
            start_x = screen.right() - self.width() + 1 - 20
        self.move(start_x, self._floor_y)
        self._anchor_x = start_x

        # 4. 时间与状态
        self._t = 0.0
        self._clock = QElapsedTimer()
        self._clock.start()
        self._last_ms = 0

        self._state = "idle"
        self._state_time = 0.0
        self._last_interaction = 0.0
        self._next_walk = random.uniform(8.0, 15.0)
        self._walk_start_pos = None
        self._walk_target = None
        self._walk_progress = 0.0

        self._fall_start_y = None
        self._fall_t = 0.0
        self._fall_duration = 0.3

        # 5. 动画参数
        self._breath_amp = 0.02
        self._breath_period = 3.6
        self._sway_amp = 1.2
        self._sway_period = 5.0
        self._allow_tilt = True
        self._allow_shake = True

        self._sx = 1.0
        self._sy = 1.0
        self._sway = 0.0
        self._tilt = 0.0
        self._shake_x = 0.0

        self._tilt_start = None
        self._next_tilt = random.uniform(5.0, 9.0)
        self._shake_t = None
        self._next_shake = random.uniform(6.0, 12.0)

        self._bounce_t = None
        self._bounce_sx = 1.0
        self._bounce_sy = 1.0

        # 6. 拖动
        self._drag_offset = QPoint()
        self._press_pos = None
        self._moved = False
        self._dragging = False

        # 7. 定时器
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self._timer.start(33)

        # 8. 鼠标穿透
        self._hwnd = int(self.winId())
        self._transparent = None
        self._poll_timer = QTimer(self)
        self._poll_timer.timeout.connect(self._poll_mouse)
        self._poll_timer.start(20)

        # 9. 系统托盘
        self._setup_tray()
        self._apply_state_params()

    def _compute_taskbar_floor_y(self):
        screen = QApplication.primaryScreen().availableGeometry()
        if self.pixmap is None:
            return screen.bottom() + 1 - self.height()
        return screen.bottom() + 1 - (self.pad + self.pixmap.height())

    # ================= 气泡逻辑 =================
    def say(self, text, duration=3000):
        if self.isVisible() and text:
            self.bubble.show_text(text, duration)
            self._update_bubble_pos()

    def _random_idle_bubble(self):
        if self._state == "idle" and self.isVisible():
            self.say(random.choice(self.LINES["idle"]))
        self._bubble_timer.start(random.randint(20000, 40000))

    def _update_bubble_pos(self):
        if self.bubble.isVisible():
            bx = self.x() + (self.width() - self.bubble.width()) // 2
            by = self.y() + self.pad - self.bubble.height() + 10
            self.bubble.move(int(bx), int(by))

    def moveEvent(self, event):
        super().moveEvent(event)
        self._update_bubble_pos()

    # ================= 托盘与显隐 =================
    def _setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        base_dir = os.path.dirname(os.path.abspath(__file__))
        icon_pixmap = QPixmap(os.path.join(base_dir, "tray_icon.png"))
        if icon_pixmap.isNull():
            icon_pixmap = self._icon_pixmap
        icon_pixmap = icon_pixmap.scaled(
            64, 64, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
        )
        self.tray_icon.setIcon(QIcon(icon_pixmap))
        self.tray_icon.setToolTip("桌面宠物")

        self.tray_menu = QMenu()
        self.action_toggle = QAction("隐藏宠物", self)
        self.action_toggle.triggered.connect(self._toggle_visibility)
        self.tray_menu.addAction(self.action_toggle)
        self.tray_menu.addSeparator()
        action_quit = QAction("退出", self)
        action_quit.triggered.connect(QApplication.instance().quit)
        self.tray_menu.addAction(action_quit)
        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.show()

    def _toggle_visibility(self):
        if self.isVisible():
            self.hide()
            self.bubble.hide()
            self.action_toggle.setText("显示宠物")
            self._timer.stop()
            self._poll_timer.stop()
            self._bubble_timer.stop()
        else:
            self.show()
            self.action_toggle.setText("隐藏宠物")
            self._timer.start(33)
            self._poll_timer.start(20)
            self._bubble_timer.start(random.randint(20000, 40000))

    # ================= 状态机 =================
    def _enter_state(self, state, now):
        if state == self._state:
            return
        old_state = self._state
        self._state = state
        self._state_time = 0.0
        self._apply_state_params()
        
        if state == "idle":
            self._next_walk = now + random.uniform(8.0, 15.0)
            self._tilt_start = None
        elif state == "walk":
            self._start_walk(now)
        elif state == "dragged":
            self._tilt = 0.0
            self._fall_start_y = None
        elif state == "sleep":
            self.say(random.choice(self.LINES["sleep"]), 2000)
        elif state == "clicked":
            if old_state == "sleep":
                self.say(random.choice(self.LINES["wakeup"]))
            else:
                self.say(random.choice(self.LINES["clicked"]))

    def _apply_state_params(self):
        if self._state == "idle":
            self._breath_amp, self._breath_period = 0.02, 3.6
            self._sway_amp, self._sway_period = 1.2, 5.0
            self._allow_tilt, self._allow_shake = True, True
        elif self._state == "walk":
            self._breath_amp, self._breath_period = 0.015, 3.0
            self._sway_amp, self._sway_period = 3.0, 0.9
            self._allow_tilt, self._allow_shake = False, False
        elif self._state == "sleep":
            self._breath_amp, self._breath_period = 0.01, 6.0
            self._sway_amp, self._sway_period = 0.3, 8.0
            self._allow_tilt, self._allow_shake = False, False
        elif self._state == "clicked":
            self._breath_amp, self._breath_period = 0.02, 3.6
            self._sway_amp, self._sway_period = 1.2, 5.0
            self._allow_tilt, self._allow_shake = False, False
        elif self._state == "dragged":
            self._breath_amp, self._breath_period = 0.005, 3.6
            self._sway_amp, self._sway_period = 0.0, 1.0
            self._allow_tilt, self._allow_shake = False, False

    def _update_state(self, now, dt):
        self._state_time += dt

        if self._state == "idle":
            if now - self._last_interaction > self.SLEEP_AFTER:
                self._enter_state("sleep", now)
            elif now >= self._next_walk and self._fall_start_y is None:
                self._enter_state("walk", now)
        elif self._state == "walk":
            self._update_walk(dt, now)
        elif self._state == "clicked":
            if self._state_time > 1.2:
                self._enter_state("idle", now)

    def _start_walk(self, now):
        self._walk_start_pos = QPoint(self.x(), self._floor_y)
        screen = QApplication.primaryScreen().availableGeometry()
        if self.pixmap:
            screen_min_x = screen.left() - self.pad
            screen_max_x = screen.right() + 1 - self.pad - self.pixmap.width()
        else:
            screen_min_x = screen.left()
            screen_max_x = screen.right() - self.width() + 1

        min_x = max(screen_min_x, int(self._anchor_x - self.WALK_RANGE))
        max_x = min(screen_max_x, int(self._anchor_x + self.WALK_RANGE))

        if max_x <= min_x:
            self._enter_state("idle", now)
            return

        current_x = self.x()
        target_x = None
        for _ in range(20):
            tx = random.randint(min_x, max_x)
            if abs(tx - current_x) >= self.WALK_MIN_DIST:
                target_x = tx
                break

        if target_x is None:
            target_x = random.randint(min_x, max_x)

        self._walk_target = QPoint(target_x, self._floor_y)
        self._walk_progress = 0.0
        self.move(self._walk_start_pos)

    def _update_walk(self, dt, now):
        if self._walk_target is None or self._walk_start_pos is None or self._state_time > 15.0:
            self._enter_state("idle", now)
            return

        dx = self._walk_target.x() - self._walk_start_pos.x()
        dist = abs(dx)
        if dist < 1:
            self._enter_state("idle", now)
            return

        self._walk_progress += (self.WALK_SPEED * dt) / dist
        if self._walk_progress >= 1.0:
            self.move(self._walk_target.x(), self._floor_y)
            self._enter_state("idle", now)
        else:
            new_x = int(self._walk_start_pos.x() + dx * self._walk_progress)
            self.move(new_x, self._floor_y)

    # ================= 下落 =================
    def _update_fall(self, dt):
        if self._fall_start_y is None or self._dragging:
            return
        self._fall_t += dt
        p = min(self._fall_t / self._fall_duration, 1.0)
        ease = 1.0 - (1.0 - p) * (1.0 - p)
        y = int(self._fall_start_y + (self._floor_y - self._fall_start_y) * ease)
        self.move(self.x(), y)
        if p >= 1.0:
            self.move(self.x(), self._floor_y)
            self._fall_start_y = None

    def _start_fall(self):
        if self.y() == self._floor_y:
            self._fall_start_y = None
            return
        self._fall_start_y = self.y()
        self._fall_t = 0.0
        dist = abs(self._floor_y - self._fall_start_y)
        self._fall_duration = max(0.12, min(dist / self.FALL_SPEED, 0.45))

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

            if gap < 0 or gap <= self.SNAP_DISTANCE:
                self._floor_y = self._taskbar_floor_y
            else:
                self._floor_y = max(self.y(), screen.top())

        self._anchor_x = self.x()
        self._start_fall()

    # ================= 每帧 =================
    def _tick(self):
        now_ms = self._clock.elapsed()
        dt = (now_ms - self._last_ms) / 1000.0
        self._last_ms = now_ms
        dt = min(dt, 0.1)
        self._t += dt
        now = self._t

        self._update_fall(dt)
        self._update_state(now, dt)
        self._update_animation(now)
        self._render_frame()
        self.update()

    def _update_animation(self, now):
        breath = math.sin(now * 2 * math.pi / self._breath_period)
        self._sy = 1.0 + self._breath_amp * breath
        self._sx = 1.0 - self._breath_amp * 0.5 * breath
        self._sway = self._sway_amp * math.sin(now * 2 * math.pi / self._sway_period)

        if self._allow_tilt:
            if self._tilt_start is None and now >= self._next_tilt:
                self._tilt_start = now
            if self._tilt_start is not None:
                p = (now - self._tilt_start) / 0.7
                if p >= 1.0:
                    self._tilt = 0.0
                    self._tilt_start = None
                    self._next_tilt = now + random.uniform(5.0, 9.0)
                else:
                    self._tilt = 7.0 * math.sin(math.pi * p)
        else:
            self._tilt = 0.0

        if self._allow_shake:
            if self._shake_t is None and now >= self._next_shake:
                self._shake_t = now
            if self._shake_t is not None:
                p = (now - self._shake_t) / 0.25
                if p >= 1.0:
                    self._shake_x = 0.0
                    self._shake_t = None
                    self._next_shake = now + random.uniform(6.0, 12.0)
                else:
                    self._shake_x = 3.0 * math.sin(p * math.pi * 8) * (1 - p)
        else:
            self._shake_x = 0.0

        if self._bounce_t is not None:
            p = (now - self._bounce_t) / 0.5
            if p >= 1.0:
                self._bounce_t = None
                self._bounce_sx = 1.0
                self._bounce_sy = 1.0
            else:
                decay = math.exp(-4 * p)
                osc = math.cos(2 * math.pi * 3 * p)
                self._bounce_sy = 1.0 - 0.15 * decay * osc
                self._bounce_sx = 1.0 + 0.10 * decay * osc

    # ================= 渲染 =================
    def _render_frame(self):
        if self.pixmap is None:
            return

        self._frame_image.fill(0)
        p = QPainter(self._frame_image)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        w = self.pixmap.width()
        h = self.pixmap.height()
        cx = self.pad + w / 2.0
        cy = self.pad + h

        p.translate(cx + self._shake_x, cy)
        p.rotate(self._sway + self._tilt)
        p.scale(self._sx * self._bounce_sx, self._sy * self._bounce_sy)
        p.translate(-cx, -cy)
        p.drawPixmap(self.pad, self.pad, self.pixmap)
        p.end()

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
            if (0 <= local.x() < self._frame_image.width()
                    and 0 <= local.y() < self._frame_image.height()):
                on_pet = self._frame_image.pixelColor(local).alpha() > self.HIT_ALPHA_THRESHOLD
            want_transparent = not on_pet
        if want_transparent != self._transparent:
            self._transparent = want_transparent
            self._set_click_through(want_transparent)

    def _set_click_through(self, enabled):
        try:
            GWL_EXSTYLE = -20
            WS_EX_TRANSPARENT = 0x20
            style = ctypes.windll.user32.GetWindowLongW(self._hwnd, GWL_EXSTYLE)
            if enabled:
                style |= WS_EX_TRANSPARENT
            else:
                style &= ~WS_EX_TRANSPARENT
            ctypes.windll.user32.SetWindowLongW(self._hwnd, GWL_EXSTYLE, style)
        except Exception as e:
            print("设置穿透失败:", e)

    # ================= 交互 =================
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._last_interaction = self._t
            if self._state == "sleep":
                self._enter_state("idle", self._t)

            self._drag_offset = (
                event.globalPosition().toPoint() - self.frameGeometry().topLeft()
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
                if (current - self._press_pos).manhattanLength() > 4:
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
                self._bounce_t = self._t
                self._enter_state("clicked", self._t)
            else:
                self._enter_state("idle", self._t)

    def contextMenuEvent(self, event):
        self._last_interaction = self._t
        menu = QMenu(self)
        
        toggle_action = QAction("隐藏宠物", self)
        toggle_action.triggered.connect(self._toggle_visibility)
        menu.addAction(toggle_action)
        
        menu.addSeparator()
        
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(QApplication.instance().quit)
        menu.addAction(quit_action)
        
        menu.exec(event.globalPos())

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            QApplication.instance().quit()
        else:
            super().keyPressEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    pet = PetWindow()
    pet.show()
    pet.activateWindow()
    pet.setFocus()
    sys.exit(app.exec())