# 桌面宠物

一个基于 Python 和 PySide6 开发的 Windows 桌面宠物。宠物可以在桌面底部随机走动、呼吸和摇摆，会根据空闲时间进入睡眠状态，也可以使用鼠标拖动、点击，并通过系统托盘菜单控制显示与退出。

## 功能

- 在桌面底部自动走动
- 待机、行走和睡眠帧动画
- 拖动宠物并松手回落
- 60 秒无操作后进入睡眠状态
- 点击宠物触发点击帧动画、随机台词和连击生气状态
- 透明气泡提示
- 宠物区域可交互，透明区域鼠标穿透
- 系统托盘菜单支持隐藏、显示和退出
- 支持按 `Esc` 退出

## 下载使用（Beta）

在 `releases/` 目录下载第一版 Beta 程序：

- `luellue-DP-Beta-v0.2.0.exe`

直接双击即可运行，无需安装 Python 环境。

- 文件大小：约 21.23 MB
- SHA256：`EA78FAB695C27CD0C5308F61E651A14A69D10C0D061D3E9369ACAFF2287A8900`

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
python -m pip install -r requirements.txt
python main.py
```

运行时需要保留以下资源：

- `pet.png`
- `tray_icon.png`
- `assets/idle/*.png`
- `assets/walk/*.png`
- `assets/sleep/*.png`
- `assets/clicked/*.png`
- `assets/angry/*.png`

## 使用 Nuitka 打包

项目使用 Nuitka 和 PySide6 插件打包为 Windows 单文件程序：

```powershell
python -m pip install -r requirements.txt
python -m pip install nuitka
python build.py
```

构建脚本会生成 `releases/luellue-DP-Beta-v0.2.0.exe`。

## 项目结构

```text
main.py                 应用入口
pet_window.py           宠物窗口、状态机、动画和交互
ui/speech_bubble.py     气泡窗口
ui/tray.py              系统托盘与菜单
pet.png                 宠物素材
tray_icon.png           系统托盘图标
tray_icon-64x64.ico     Windows 程序图标
assets/idle/             待机帧动画
assets/walk/             行走帧动画
assets/sleep/            睡眠帧动画
assets/clicked/          普通点击帧动画
assets/angry/            连击生气帧动画
releases/               正式发布的 Beta 程序
build.py                Nuitka 打包脚本
config.py               动画、行为、气泡、资源和界面常量
requirements.txt        运行依赖
```

## 修改配置

可修改 `config.py` 中的集中配置：

- `BEHAVIOR`：睡眠、走动、下落和吸附参数
- `ANIMATION`：帧率、定时器间隔和拖动偏移
- `BUBBLE`：气泡尺寸、字体和显示时长
- `WINDOW`：窗口尺寸和鼠标穿透阈值
- `RESOURCE`：图片与帧动画资源路径
- `UI`：托盘提示和菜单文案
- `LINES`：随机台词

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

