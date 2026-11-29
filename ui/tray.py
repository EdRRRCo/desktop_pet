"""系统托盘图标与菜单。"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

import paths
from config import RESOURCE, UI, WINDOW


def setup_tray(owner) -> None:
    """为宠物窗口创建系统托盘图标和菜单。

    ``owner`` 为 ``PetWindow`` 实例，需提供 ``_icon_pixmap``、
    ``_toggle_visibility`` 等内部接口。
    """
    owner.tray_icon = QSystemTrayIcon(owner)

    # 优先使用自定义托盘图标，缺失时回退到当前宠物帧。
    icon_pixmap = QPixmap(str(paths.ASSETS_DIR / RESOURCE.tray_icon))
    if icon_pixmap.isNull():
        icon_pixmap = owner._icon_pixmap
    icon_pixmap = icon_pixmap.scaled(
        WINDOW.tray_icon_size,
        WINDOW.tray_icon_size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.FastTransformation,
    )

    owner.tray_icon.setIcon(QIcon(icon_pixmap))
    owner.tray_icon.setToolTip(UI.tray_tooltip)

    owner.tray_menu = QMenu()
    owner.action_toggle = QAction(UI.hide_label, owner)
    owner.action_toggle.triggered.connect(owner._toggle_visibility)
    owner.tray_menu.addAction(owner.action_toggle)
    owner.tray_menu.addSeparator()

    action_quit = QAction(UI.quit_label, owner)
    action_quit.triggered.connect(QApplication.instance().quit)
    owner.tray_menu.addAction(action_quit)

    owner.tray_icon.setContextMenu(owner.tray_menu)
    owner.tray_icon.show()
