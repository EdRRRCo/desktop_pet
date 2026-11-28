from pathlib import Path

from PySide6.QtGui import QAction, QIcon, QPixmap
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from config import RESOURCE, UI, WINDOW


def setup_tray(owner):
    """为宠物窗口创建系统托盘图标和菜单。"""
    owner.tray_icon = QSystemTrayIcon(owner)
    base_dir = Path(__file__).resolve().parent.parent

    # 优先使用自定义托盘图标，缺失时回退到当前宠物帧。
    icon_pixmap = QPixmap(str(base_dir / RESOURCE.tray_icon))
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
