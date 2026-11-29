"""帧动画加载、选择与播放（``AnimationMixin``）。"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap, QTransform

import paths
from config import ANIMATION, RESOURCE, WINDOW
from pet.states import PetState


class AnimationMixin:
    """负责序列帧的加载、按状态选择帧序列以及逐帧推进。

    依赖 ``self._state``（来自状态机）与 ``self._is_dragging_fast``（来自交互）。
    """

    # ---- 初始化 -----------------------------------------------------------
    def _init_animation(self) -> None:
        """加载所有状态的序列帧，并确定当前显示用的静态兜底图。"""
        assets = paths.ASSETS_DIR
        self.idle_frames = self._load_frames(assets / RESOURCE.idle_frames)
        self.walk_frames_right = self._load_frames(assets / RESOURCE.walk_frames)
        self.sleep_frames = self._load_frames(assets / RESOURCE.sleep_frames)
        self.clicked_frames = self._load_frames(assets / RESOURCE.clicked_frames)
        self.angry_frames = self._load_frames(assets / RESOURCE.angry_frames)
        self.dragged_frames = self._load_frames(assets / RESOURCE.dragged_frames)
        self.dragged_fast_frames = self._load_frames(assets / RESOURCE.dragged_fast_frames)
        self.drinking_frames = self._load_frames(assets / RESOURCE.drinking_frames)

        # 朝左的行走帧通过水平翻转朝右帧得到。
        self.walk_frames_left = [
            pixmap.transformed(QTransform().scale(-1, 1))
            for pixmap in self.walk_frames_right
        ]
        self._facing_right = True

        # 静态图作为序列帧缺失时的兜底显示。
        self.default_pixmap = QPixmap(str(assets / RESOURCE.default_image))
        if not self.default_pixmap.isNull():
            self.default_pixmap = self.default_pixmap.scaledToHeight(
                ANIMATION.display_height,
                Qt.TransformationMode.FastTransformation,
            )

        self.pad = WINDOW.frame_padding
        if self.idle_frames:
            self.pixmap = self.idle_frames[0]
        elif not self.default_pixmap.isNull():
            self.pixmap = self.default_pixmap
        else:
            self.pixmap = None

        if self.pixmap is not None:
            self.resize(
                self.pixmap.width() + 2 * self.pad,
                self.pixmap.height() + 2 * self.pad,
            )
            self._icon_pixmap = self.pixmap
        else:
            self.resize(WINDOW.fallback_size, WINDOW.fallback_size)
            self._icon_pixmap = QPixmap(
                WINDOW.tray_icon_size, WINDOW.tray_icon_size
            )

        self._frame_image = QImage(
            self.size(), QImage.Format.Format_ARGB32_Premultiplied
        )
        self._frame_image.fill(0)

        self.current_frame = 0
        self.frame_time = 0.0
        self.current_fps = ANIMATION.idle_fps

    # ---- 帧加载 -----------------------------------------------------------
    def _load_frames(self, folder: Path) -> list[QPixmap]:
        """按文件名数字顺序加载目录下所有 PNG 帧，并统一缩放到显示高度。"""
        frames: list[QPixmap] = []
        if not folder.is_dir():
            return frames

        numbered: list[tuple[int, Path]] = []
        for frame_path in folder.glob("*.png"):
            try:
                index = int(frame_path.stem)
            except ValueError:
                continue
            numbered.append((index, frame_path))

        for _, frame_path in sorted(numbered):
            pixmap = QPixmap(str(frame_path))
            if pixmap.isNull():
                continue
            pixmap = pixmap.scaledToHeight(
                ANIMATION.display_height,
                Qt.TransformationMode.FastTransformation,
            )
            frames.append(pixmap)
        return frames

    # ---- 帧选择 -----------------------------------------------------------
    def _select_frames(self) -> list[QPixmap]:
        """根据当前状态与朝向选择要播放的帧序列，缺失时回退到 idle。"""
        state = self._state
        if state is PetState.WALK:
            if self.walk_frames_right:
                return (
                    self.walk_frames_right
                    if self._facing_right
                    else self.walk_frames_left
                )
            return self.idle_frames
        if state is PetState.SLEEP:
            return self.sleep_frames or self.idle_frames
        if state is PetState.ANGRY:
            return self.angry_frames or self.idle_frames
        if state is PetState.DRINKING:
            return self.drinking_frames or self.idle_frames
        if state is PetState.CLICKED:
            return self.clicked_frames or self.idle_frames
        if state is PetState.DRAGGED:
            if self._is_dragging_fast and self.dragged_fast_frames:
                self.current_fps = ANIMATION.dragged_fast_fps
                return self.dragged_fast_frames
            if self.dragged_frames:
                self.current_fps = ANIMATION.dragged_fps
                return self.dragged_frames
            return self.idle_frames
        return self.idle_frames

    # ---- 帧推进 -----------------------------------------------------------
    def _advance_frame(self, dt: float, frames: list[QPixmap]) -> None:
        """按当前帧率推进序列帧索引。"""
        if len(frames) > 1:
            self.frame_time += dt
            frame_duration = 1.0 / self.current_fps
            if self.frame_time >= frame_duration:
                self.frame_time -= frame_duration
                self.current_frame = (self.current_frame + 1) % len(frames)
        else:
            self.current_frame = 0
