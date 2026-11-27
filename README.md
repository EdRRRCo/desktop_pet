# 桌面宠物

一个基于 Python 和 PySide6 开发的 Windows 桌面宠物。宠物可以在桌面底部随机走动、呼吸和摇摆，会根据空闲时间进入睡眠状态，也可以使用鼠标拖动、点击，并通过系统托盘菜单控制显示与退出。

## 功能

- 在桌面底部自动走动
- 呼吸、摇摆、倾斜与抖动动画
- 拖动宠物并松手回落
- 60 秒无操作后进入睡眠状态
- 点击宠物触发弹跳和随机台词
- 透明气泡提示
- 宠物区域可交互，透明区域鼠标穿透
- 系统托盘菜单支持隐藏、显示和退出
- 支持按 `Esc` 退出

## 下载使用（Beta）

在 `releases/` 目录下载第一版 Beta 程序：

- `桌面宠物-Beta-v0.1.0.exe`

直接双击即可运行，无需安装 Python 环境。

- 文件大小：约 21.81 MB
- SHA256：`4A2C7A69CF28AD0296EE7EABEA7426BFFB8F9E65226BE132CFFD6FC0DE5EB182`

Windows 可能提示未知发布者或安全警告，请确认程序来源后再运行。

## 操作说明

- 左键拖动：移动宠物
- 左键点击：触发弹跳和随机台词
- 右键点击：打开菜单
- 系统托盘：隐藏、显示或退出宠物
- `Esc`：退出程序

## 源码运行

需要 Windows 11/10 和 Python 3。推荐使用虚拟环境：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install PySide6
python main.py
```

运行时需要将以下资源与 `main.py` 放在同一目录：

- `pet.png`
- `tray_icon.png`

## 使用 Nuitka 打包

项目已使用 Nuitka 和 PySide6 插件打包为 Windows 单文件程序：

```powershell
python -m nuitka --standalone --onefile --windows-console-mode=disable --windows-icon-from-ico=tray_icon-64x64.ico --enable-plugin=pyside6 --include-data-files=pet.png=pet.png --include-data-files=tray_icon.png=tray_icon.png --output-filename="桌面宠物-Beta-v0.1.0.exe" main.py
```

## 项目结构

```text
main.py                 主程序与宠物逻辑
pet.png                 宠物素材
tray_icon.png           系统托盘图标
tray_icon-64x64.ico     Windows 程序图标
PNG/                    原始图片资源
releases/               正式发布的 Beta 程序
```

## Beta 已知限制

- 当前主要针对 Windows 桌面环境设计
- 暂不支持多显示器独立位置配置
- 暂无配置界面和自定义台词界面
- 首次运行可能被杀毒软件误报或拦截
- 图片资源应保留在源码运行目录中

## 技术栈

- Python
- PySide6 / Qt
- Windows API（鼠标穿透）
- Nuitka（单文件打包）

## 许可证

可根据实际用途补充许可证文件。若公开发布，请确认宠物图片、图标和其他素材具有可分发权限。
