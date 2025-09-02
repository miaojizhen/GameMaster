from dataclasses import dataclass
from typing import Tuple


@dataclass
class ADBConfig:
    """ADB相关配置"""
    default_device: str = ""
    screenshot_timeout: float = 1.0
    tap_duration: float = 0.1
    joystick_duration: float = 0.5
    joystick_area: Tuple[int, int] = (100, 100)
    rotate_speed: int = 200
    game_package: str = "com.dn.lzgsj3"
    game_activity: str = "org.cocos2dx.cpp.AppActivity"
