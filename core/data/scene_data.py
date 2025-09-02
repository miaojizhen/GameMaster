from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Dict, Any, List, Deque
from collections import deque
import json

# 替换SceneType枚举为简单映射表
SCENE_TYPES = {
    'default': 0,
    'login': 1,
    'tutorial': 2,
    'dungeon': 3,
    'chaos': 4,
    'gold': 5,

}

SCENE_NAMES = {
    0: 'default',
    1: 'login',
    2: 'tutorial',
    3: 'dungeon',
    4: 'chaos',
    5: 'gold',
}

@dataclass
class SceneTransition:
    """场景转换记录
    包含场景切换的时间戳和原因
    """
    from_scene: int
    to_scene: int
    reason: str = "unknown"  # 切换原因
    confidence: float = 0.0  # 置信度


@dataclass
class SceneContext:
    """场景上下文信息
    包含场景类型和相关元数据
    
    Attributes:
        scene_type: 当前场景类型
        confidence: 检测置信度（0-1）
        metadata: 场景元数据
    """
    scene_type: int = SCENE_TYPES.get('default', 0)  # 默认场景类型为0
    confidence: float = 0.0  # 置信度（0-1）
    metadata: Dict[str, Any] = field(default_factory=dict)  # 场景元数据

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'scene_type': self.scene_type,  # 转换为数值
            'confidence': self.confidence,
            'metadata': self.metadata
        }
