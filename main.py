"""桌面宠物应用入口。"""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from pet import PetWindow


def main() -> int:
    """初始化 Qt 应用并启动桌面宠物窗口。"""
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    pet = PetWindow()
    pet.show()
    pet.activateWindow()
    pet.setFocus()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
