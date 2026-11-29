"""宠物运行状态枚举。"""

from __future__ import annotations

from enum import Enum


class PetState(str, Enum):
    """宠物所处的状态。

    继承 ``str`` 以便在日志与调试中直接打印状态名，
    同时避免在代码中散落字符串魔法值。
    """

    IDLE = "idle"        # 待机
    WALK = "walk"        # 走动
    SLEEP = "sleep"      # 睡眠
    DRAGGED = "dragged"  # 被拖拽
    CLICKED = "clicked"  # 被点击
    ANGRY = "angry"      # 连击生气
    DRINKING = "drinking"  # 喝西瓜汁
