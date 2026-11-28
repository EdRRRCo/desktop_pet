from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BehaviorConfig:
    sleep_after_seconds: float = 60.0
    sleep_duration_seconds: float = 180.0
    walk_speed: float = 80.0
    walk_min_distance: float = 50.0
    walk_range: float = 150.0
    walk_max_attempts: int = 20
    walk_timeout_seconds: float = 15.0
    next_walk_min_seconds: float = 8.0
    next_walk_max_seconds: float = 15.0
    fall_speed: float = 1500.0
    fall_duration_default: float = 0.3
    fall_duration_min: float = 0.12
    fall_duration_max: float = 0.45
    snap_distance: float = 30.0
    combo_interval_seconds: float = 0.6  # 连击判定时间间隔（秒）


@dataclass(frozen=True)
class AnimationConfig:
    display_height: int = 96
    idle_fps: float = 6.0
    walk_fps: float = 6.0
    sleep_fps: float = 2.0
    clicked_fps: float = 6.0
    dragged_fps: float = 6.0
    angry_fps: float = 12.0            # 生气动画 12 帧/秒
    clicked_duration_seconds: float = 1.2
    angry_duration_seconds: float = 1.0 # 生气动画停留时间
    main_tick_interval_ms: int = 33
    max_tick_delta_seconds: float = 0.1
    mouse_poll_interval_ms: int = 20
    drag_threshold_px: int = 4
    dragged_y_offset: int = -5


@dataclass(frozen=True)
class BubbleConfig:
    font_family: str = "Microsoft YaHei"
    font_size: int = 10
    min_width: int = 80
    horizontal_padding: int = 30
    height: int = 40
    tail_height: int = 12
    duration_ms: int = 3000
    sleep_duration_ms: int = 2000
    idle_interval_min_ms: int = 20000
    idle_interval_max_ms: int = 40000
    corner_radius: int = 10


@dataclass(frozen=True)
class WindowConfig:
    fallback_size: int = 144
    frame_padding: int = 10
    tray_icon_size: int = 64
    initial_right_offset: int = 20
    hit_alpha_threshold: int = 128


@dataclass(frozen=True)
class UIConfig:
    tray_tooltip: str = "桌面小略"
    hide_label: str = "隐藏宠物"
    show_label: str = "显示宠物"
    quit_label: str = "退出"


@dataclass(frozen=True)
class ResourceConfig:
    default_image: str = "pet.png"
    tray_icon: str = "tray_icon.png"
    tray_icon_ico: str = "tray_icon-64x64.ico"
    idle_frames: str = "assets/idle"
    walk_frames: str = "assets/walk"
    sleep_frames: str = "assets/sleep"
    clicked_frames: str = "assets/clicked"
    angry_frames: str = "assets/angry"


LINES = {
    "idle": (
        "除了我没人会把话说直白了。",
        "你在哪里里～～",
        "喝杯西瓜汁吧。嘿嘿",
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
        "不陪你了！哼！",
    ),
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


BEHAVIOR = BehaviorConfig()
ANIMATION = AnimationConfig()
BUBBLE = BubbleConfig()
WINDOW = WindowConfig()
RESOURCE = ResourceConfig()
UI = UIConfig()