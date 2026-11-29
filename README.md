# 桌面宠物

一个基于 Python 和 PySide6 开发的 Windows 桌面宠物。宠物可以在桌面底部随机走动、呼吸和摇摆，会根据空闲时间进入睡眠状态，也可以使用鼠标拖动、点击，并通过系统托盘菜单控制显示与退出。

## 功能

- 在桌面底部自动走动
- 待机、行走、睡眠、点击与生气帧动画
- 随机待机台词触发喝西瓜汁动画（6 FPS，持续 5 秒）
- 拖动宠物并松手回落，快速甩动触发快速拖拽动画
- 60 秒无操作后进入睡眠状态
- 点击宠物触发跳跃反馈、随机台词和连击生气状态
- 透明气泡提示
- 宠物区域可交互，透明区域鼠标穿透
- 系统托盘菜单支持隐藏、显示和退出
- 支持按 `Esc` 退出

## 下载使用（Beta）

在 `releases/` 目录下载 v0.3.0 Beta 程序：

- `luellue-DP-Beta-v0.3.0.exe`

直接双击即可运行，无需安装 Python 环境。

- 文件大小：约 21.25 MB
- SHA256：`3B0467AB7568D55A7C7FCD8986F98326547D8530B8B45EC4961B349024B8552E`

Windows 可能提示未知发布者或安全警告，请确认程序来源后再运行。

## 操作说明

- 左键拖动：移动宠物
- 左键点击：触发跳跃和随机台词，连续点击会生气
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

运行时需要保留 `assets/` 目录下的资源：

- `assets/images/pet.png`（兜底静态图）
- `assets/images/tray_icon.png`（托盘图标）
- `assets/idle/*.png`、`assets/walk/*.png`、`assets/sleep/*.png`
- `assets/angry/*.png`、`assets/dragged/*.png`
- `assets/drinking/0.png` 至 `assets/drinking/3.png`（喝西瓜汁动画帧）

> 点击（`clicked`）与快速拖拽（`dragged_fast`）的动画素材暂缺，
> 运行时会自动回退到待机帧和普通拖拽帧，不影响使用。

## 使用 Nuitka 打包

项目使用 Nuitka 和 PySide6 插件打包为 Windows 单文件程序：

```powershell
python -m pip install -r requirements.txt
python -m pip install nuitka
python build.py
```

构建脚本会读取 `config.py` 中的版本号，生成
`releases/luellue-DP-Beta-v<版本号>.exe`。

## 项目结构

```text
main.py                  应用入口
config.py                集中配置（行为/动画/气泡/窗口/资源/界面/台词）
paths.py                 项目路径常量
pet/                     宠物核心包
  window.py              主窗口：组装各模块并驱动主循环
  states.py              状态枚举
  state_machine.py       状态机
  animation.py           帧加载与动画播放
  behavior.py            走动、下落与跳跃
  interaction.py         鼠标拖拽、点击连击、右键菜单
  rendering.py           绘制与鼠标穿透
ui/                      界面辅助
  speech_bubble.py       气泡窗口
  tray.py                系统托盘与菜单
assets/                  资源
  images/                静态图片（宠物图、托盘图标）
  idle/ walk/ sleep/     各状态动画帧
  angry/ dragged/
  drinking/              喝西瓜汁动画帧（6 FPS，持续 5 秒）
build.py                 Nuitka 打包脚本
requirements.txt         运行依赖
```

## 修改配置

可修改 `config.py` 中的集中配置：

- `BEHAVIOR`：睡眠、走动、下落、吸附和连击判定参数
- `ANIMATION`：帧率、状态时长、跳跃反馈和拖拽判定
- `BUBBLE`：气泡尺寸、字体和显示时长
- `WINDOW`：窗口尺寸和鼠标穿透阈值
- `RESOURCE`：图片与帧动画资源路径
- `UI`：托盘提示和菜单文案
- `LINES`：随机台词
- `VERSION`：应用版本号（打包与 README 引用）

## Beta 已知限制

- 当前主要针对 Windows 桌面环境设计
- 暂不支持多显示器独立位置配置
- 暂无配置界面和自定义台词界面
- 点击与快速拖拽动画素材暂缺，暂用回退帧
- 首次运行可能被杀毒软件误报或拦截

## 技术栈

- Python
- PySide6 / Qt
- Windows API（鼠标穿透）
- Nuitka（单文件打包）
