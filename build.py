from __future__ import annotations

import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
OUTPUT_NAME = "luellue-DP-Beta-v0.2.0.exe"


def main() -> int:
    release_dir = PROJECT_ROOT / "releases"
    release_dir.mkdir(parents=True, exist_ok=True)

    command = [
        sys.executable,
        "-m",
        "nuitka",
        "--standalone",
        "--onefile",
        "--windows-console-mode=disable",
        "--enable-plugin=pyside6",
        f"--windows-icon-from-ico={PROJECT_ROOT / 'tray_icon-64x64.ico'}",
        f"--include-data-files={PROJECT_ROOT / 'pet.png'}=pet.png",
        f"--include-data-files={PROJECT_ROOT / 'tray_icon.png'}=tray_icon.png",
        f"--include-data-dir={PROJECT_ROOT / 'assets'}=assets",
        f"--output-dir={release_dir}",
        f"--output-filename={OUTPUT_NAME}",
        str(PROJECT_ROOT / "main.py"),
    ]

    completed = subprocess.run(command, cwd=PROJECT_ROOT, check=False)
    if completed.returncode == 0:
        print(f"Build complete: {release_dir / OUTPUT_NAME}")
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
