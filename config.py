"""集中配置：行为、动画、气泡、窗口、资源与界面常量。

所有可调参数集中在本文件，便于统一修改。配置对象均为只读
（``frozen=True``），运行期间不应被修改。
"""

from __future__ import annotations

from dataclasses import dataclass

# 应用版本，``build.py`` 与 README 均引用此值。
VERSION = "0.3.0"


@dataclass(frozen=True)
class BehaviorConfig:
    """宠物行为参数：睡眠、走动、下落、吸附与连击判定。"""

    # 睡眠
    sleep_after_seconds: float = 60.0      # 无操作多久后入睡（秒）
    sleep_duration_seconds: float = 180.0  # 睡眠时长（秒）

    # 走动
    walk_speed: float = 80.0               # 走动速度（像素/秒）
    walk_min_distance: float = 50.0        # 单次走动的最短距离（像素）
    walk_range: float = 150.0              # 以锚点为中心的走动范围（像素）
    walk_max_attempts: int = 20            # 随机目标点的最大尝试次数
    walk_timeout_seconds: float = 15.0     # 单次走动超时（秒）
    next_walk_min_seconds: float = 8.0     # 下次走动的最短间隔（秒）
    next_walk_max_seconds: float = 15.0    # 下次走动的最长间隔（秒）

    # 下落与吸附
    fall_speed: float = 1500.0             # 下落速度（像素/秒）
    fall_duration_default: float = 0.3     # 默认下落时长（秒）
    fall_duration_min: float = 0.12        # 下落时长下限（秒）
    fall_duration_max: float = 0.45        # 下落时长上限（秒）
    snap_distance: float = 30.0            # 距任务栏多近时吸附回地面（像素）

    # 连击判定
    fast_combo_threshold: float = 0.25     # 小于此间隔（秒）直接判定为快速连击
    combo_interval_seconds: float = 1.0    # 普通连击窗口（秒），累计超过 3 次生气


@dataclass(frozen=True)
class AnimationConfig:
    """动画帧率、状态时长与定时器间隔。"""

    display_height: int = 96               # 所有帧统一缩放到的显示高度（像素）

    # 各状态帧率（帧/秒）
    idle_fps: float = 6.0
    walk_fps: float = 6.0
    sleep_fps: float = 2.0
    clicked_fps: float = 6.0
    dragged_fps: float = 6.0
    dragged_fast_fps: float = 12.0
    angry_fps: float = 12.0
    drinking_fps: float = 6.0               # 喝西瓜汁动画帧率

    # 状态持续时间（秒）
    clicked_duration_seconds: float = 1.2
    angry_duration_seconds: float = 1.0
    drinking_duration_seconds: float = 5.0 # 喝西瓜汁动画时长

    # 跳跃反馈
    jump_duration_seconds: float = 0.3     # 点击时的跳跃总时长（秒）
    jump_height_px: int = 15               # 跳跃最高点高度（像素）

    # 定时器
    main_tick_interval_ms: int = 33        # 主动画定时器间隔
    max_tick_delta_seconds: float = 0.1    # 单帧 delta 上限，防止卡顿后跳变
    mouse_poll_interval_ms: int = 20       # 鼠标穿透轮询间隔

    # 拖拽判定
    drag_threshold_px: int = 4             # 位移超过该值才判定为拖拽（像素）
    dragged_y_offset: int = -5             # 拖拽时帧的悬空偏移（像素）
    drag_fast_speed_threshold: float = 800.0  # 超过该速度（像素/秒）判定为快速拖拽


@dataclass(frozen=True)
class BubbleConfig:
    """气泡窗口的样式与显示时长。"""

    font_family: str = "Microsoft YaHei"
    font_size: int = 10
    min_width: int = 80
    horizontal_padding: int = 30
    height: int = 40
    tail_height: int = 12
    tail_half_width: int = 8                 # 尾巴底边半宽
    corner_radius: int = 10
    pet_gap: int = 10                        # 气泡与宠物顶部的间距

    duration_ms: int = 3000                # 普通台词显示时长
    sleep_duration_ms: int = 2000          # 睡眠台词显示时长
    idle_interval_min_ms: int = 20000      # 闲置台词最短间隔
    idle_interval_max_ms: int = 40000      # 闲置台词最长间隔


@dataclass(frozen=True)
class WindowConfig:
    """窗口尺寸与鼠标穿透相关参数。"""

    fallback_size: int = 144               # 无图片资源时的占位窗口尺寸
    frame_padding: int = 10                # 帧四周留白，避免边缘被裁切
    tray_icon_size: int = 64
    initial_right_offset: int = 20         # 初始位置距屏幕右缘的偏移
    hit_alpha_threshold: int = 128         # 像素 alpha 超过该值才算命中宠物
    fallback_color: str = "#50a0ff"        # 无图片资源时占位圆的颜色


@dataclass(frozen=True)
class UIConfig:
    """托盘与菜单文案。"""

    tray_tooltip: str = "桌面小略"
    hide_label: str = "隐藏宠物"
    show_label: str = "显示宠物"
    quit_label: str = "退出"


@dataclass(frozen=True)
class ResourceConfig:
    """资源路径，均相对 ``paths.ASSETS_DIR``。"""

    # 静态图片
    default_image: str = "images/pet.png"
    tray_icon: str = "images/tray_icon.png"
    tray_icon_ico: str = "images/tray_icon-64x64.ico"

    # 动画帧目录
    idle_frames: str = "idle"
    walk_frames: str = "walk"
    sleep_frames: str = "sleep"
    clicked_frames: str = "clicked"        # 素材暂缺，运行时会回退到 idle 帧
    angry_frames: str = "angry"
    dragged_frames: str = "dragged"
    dragged_fast_frames: str = "dragged_fast"  # 素材暂缺，回退到普通拖拽帧
    drinking_frames: str = "drinking"


DRINKING_LINE = "喝杯西瓜汁吧。嘿嘿"


# 各状态的随机台词。
LINES = {
    "idle": (
        "除了我没人会把话说直白了。",
        "你在哪里里～～",
        DRINKING_LINE,
        "有点想吃五花肉了……呜呜。",
        "发什么呆呢，看我。",
    ),
    "clicked": (
        "饶你一命。",
        "干嘛？戳我干嘛！呀！",
        "别碰我的角！",
        "哎呀！好痒～嘿嘿",
        "那又怎样？",
        "什么玩意儿～",
    ),
    "angry": (
        "再看我把你嘴给撕烂了。",
        "烦死啦！别再戳了！",
        "我要生气了！呀！",
        "你干嘛一直戳我！",
        "不陪你玩了！哼！",
    ),
    "drinking": (DRINKING_LINE,),
    "sleep": (
        "失眠症太累了……先眯一会儿。",
        "就睡一小会儿……别叫我……",
        "Zzz……梦里没有行程……",
        "如果能不睡觉也不会累就好了……",
        "火锅……等我醒了再吃……",
        "好想Seven啊……一起睡……",
    ),
    "wakeup": (
        "唔……你终于理我了。",
        "谁吵醒我！我正在梦火锅……",
        "我一直都在。",
        "醒了醒了，别戳了。",
        "呜……刚梦到Seven了。",
    ),
    "self_wakeup": (
        "唔……睡饱了，嘿嘿。",
        "伸个懒腰～",
        "几点了？你是不是又摸鱼了？",
        "睡醒啦，继续加油工作哦！",
    ),
}


# 配置单例。运行期间只读，不应重新赋值。
BEHAVIOR = BehaviorConfig()
ANIMATION = AnimationConfig()
BUBBLE = BubbleConfig()
WINDOW = WindowConfig()
UI = UIConfig()
RESOURCE = ResourceConfig()
