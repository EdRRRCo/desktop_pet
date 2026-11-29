"""项目路径常量。

集中管理项目内的目录和资源路径，避免各模块重复推导 ``BASE_DIR``。
所有路径统一以 ``BASE_DIR`` 为基准，保证源码运行与 Nuitka 打包后一致。
"""

from __future__ import annotations

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
"""项目根目录（``main.py`` 所在目录）。"""

ASSETS_DIR = BASE_DIR / "assets"
"""资源根目录，包含静态图片、原始素材与各状态动画帧。"""
