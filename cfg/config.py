"""
集中管理所有项目配置参数
使用类封装不同类型的配置，保持与现有代码风格一致
"""
from typing import  Tuple
from dataclasses import dataclass

@dataclass
class PathConfig:
    """路径配置"""
    model_dir: str = "models/"
    data_dir: str = "data/"
    log_dir: str = "logs/"
    recording_dir: str = "data/recordings/"
    action_dir: str = "data/actions/"


@dataclass
class UIRegionConfig:
    """UI区域配置"""
    level: Tuple[int, int, int, int] = (16, 116, 29, 29)
    map_name: Tuple[int, int, int, int] = (1620, 7, 212, 56)
    hp: Tuple[int, int, int, int] = (165, 60, 300, 22)
    mp: Tuple[int, int, int, int] = (155, 90, 300, 22)
    fp: Tuple[int, int, int, int] = (145, 115, 300, 22)
    guide_text: Tuple[int, int, int, int] = (720, 150, 500, 170)