"""Nuitka 单文件打包脚本。"""

from __future__ import annotations

import subprocess
import sys

import paths
from config import RESOURCE, VERSION

OUTPUT_NAME = f"luellue-DP-Beta-v{VERSION}.exe"


def main() -> int:
    """使用 Nuitka 把项目打包为 Windows 单文件程序。"""
    release_dir = paths.BASE_DIR / "releases"
    release_dir.mkdir(parents=True, exist_ok=True)

    command = [
        sys.executable,
        "-m",
        "nuitka",
        "--standalone",
        "--onefile",
        "--windows-console-mode=disable",
        "--enable-plugin=pyside6",
        f"--windows-icon-from-ico={paths.ASSETS_DIR / RESOURCE.tray_icon_ico}",
        f"--include-data-dir={paths.ASSETS_DIR}=assets",
        f"--output-dir={release_dir}",
        f"--output-filename={OUTPUT_NAME}",
        str(paths.BASE_DIR / "main.py"),
    ]

    completed = subprocess.run(command, cwd=paths.BASE_DIR, check=False)
    if completed.returncode == 0:
        print(f"打包完成: {release_dir / OUTPUT_NAME}")
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
