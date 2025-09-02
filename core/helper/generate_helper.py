import random
from typing import Dict, Any

from cfg import ActionConfig
from core.data.obs_data import DetectionResult, FixAction, ObsData

import random

class GenerateHelper:
    """动作生成静态工具类"""
    @staticmethod
    def get_close_action(obs: ObsData):
        close = next((c for c in obs.commons if c.class_name == '关闭按钮'), None)
        if close:
            return GenerateHelper.get_common_action(close)
        return {}

    @staticmethod
    def get_button_action(detection_result: DetectionResult) -> Dict[str, Any]:
        """
        根据DetectionResult生成 button_action 类型的动作字典
        Args:
            detection_result (DetectionResult): YOLO检测结果对象
        Returns:
            Dict[str, Any]: 包含动作类型的字典
                - action_type: 固定为 button_action（=4）
                - params: DetectionResult 对象
        """
        config = ActionConfig()
        return {
            'action_type': config.button_action,
            'params': detection_result
        }

    @staticmethod
    def get_skill_action(skill_result: DetectionResult) -> Dict[str, Any]:
        config = ActionConfig()
        return {
            'action_type': config.skill_action,
            'params': skill_result
        }

    @staticmethod
    def get_fix_skill_action(fix_action: FixAction) -> Dict[str, Any]:
        config = ActionConfig()
        return {
            'action_type': config.skill_action,
            'params': fix_action
        }

    @staticmethod
    def get_common_action(common_result: DetectionResult) -> Dict[str, Any]:
        config = ActionConfig()
        if common_result.class_name == "对话" and common_result.text == "":
            return {}
        return {
            'action_type': config.common_action,
            'params': common_result
        }

    @staticmethod
    def get_view_action(dx: float = None, dy: float = None, duration: int = None) -> Dict[str, Any]:
        """生成视角控制动作

        Args:
            dx: 水平方向偏移量[-1,1]，若为None则随机生成
            dy: 垂直方向偏移量[-1,1]，若为None则随机生成
            duration: 持续时间(300-1500ms)，若为None则随机生成
        """
        dx = random.uniform(-1, 1) if dx is None else dx
        dy = random.uniform(-1, 1) if dy is None else dy
        duration = random.randint(300, 1500) if duration is None else duration
        # 参数验证
        dx = max(-1.0, min(1.0, dx))
        dy = max(-1.0, min(1.0, dy))
        duration = max(300, min(1500, duration))

        config = ActionConfig()
        return {
            'action_type': config.view_action,
            'params': (dx, dy, duration)
        }

    @staticmethod
    def get_move_action(dx: float = None, dy: float = None, duration: int = None) -> Dict[str, Any]:
        """生成移动控制动作

        Args:
            dx: 水平方向偏移量[-1,1]，若为None则随机生成
            dy: 垂直方向偏移量[-1,1]，若为None则随机生成
            duration: 持续时间(300-1500ms)，若为None则随机生成
        """

        dx = random.uniform(-1, 1) if dx is None else dx
        dy = random.uniform(-1, 1) if dy is None else dy
        duration = random.randint(300, 1500) if duration is None else duration
        # 参数验证
        dx = max(-1.0, min(1.0, dx))
        dy = max(-1.0, min(1.0, dy))
        duration = max(300, min(1500, duration))

        config = ActionConfig()
        return {
            'action_type': config.move_action,
            'params': (dx, dy, duration)
        }

    @staticmethod
    def generate_default_action():
        """生成探索性小幅度动作，优先随机移动，其次视角调整"""
        # 60%概率优先尝试移动动作
        if random.random() < 0.6:
            # 小幅移动动作（符合探索动作参数优化规范）
            dx = random.uniform(-0.3, 0.3)
            dy = random.uniform(-0.3, 0.3)
            duration = random.randint(300, 600)
            return GenerateHelper.get_move_action(
                dx=dx,
                dy=dy,
                duration=duration
            )

        # 40%概率尝试视角调整
        dx = random.uniform(-0.2, 0.2)
        dy = random.uniform(-0.1, 0.1)
        duration = random.randint(200, 400)
        return GenerateHelper.get_view_action(
                dx=dx,
                dy=dy,
                duration=duration
            )
