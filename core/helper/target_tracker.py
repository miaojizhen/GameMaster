import random
from collections import deque
from typing import Deque, List, Optional

import numpy as np

from cfg import ActionConfig
from core.data.obs_data import DetectionResult
from core.helper.generate_helper import GenerateHelper
from utils import GameLogger


class TargetTracker:
    def __init__(self,device_id: str):
        self.device_id = device_id
        self.logger = GameLogger("TargetTracker")
        self.detected_targets: Deque[dict] = deque(maxlen=5)  # 缓存最近5帧检测结果
        self.missed_frames = 0  # 连续未检测到目标的帧数
        self.last_action = None  # 记录上次动作用于平滑处理
        self.generate_helper = GenerateHelper()
        # 初始化目标追踪配置参数
        self.min_duration = ActionConfig.move_duration_min
        self.max_duration = ActionConfig.move_duration_max
        self.min_distance = 0.1  # 最小移动距离阈值
        self.max_distance = 1.5  # 最大归一化距离

    def generate_tracking_action(self, target: DetectionResult, player: Optional[DetectionResult] = None) -> dict:
        """根据目标位置生成追踪动作

        Args:
            target: 目标对象
            player: 玩家角色对象，默认为None
        """
        # 处理起点位置
        if player:
            x1, y1, x2, y2 = player.bbox
            player_center_x = (x1 + x2) / 2
            player_center_y = (y1 + y2) / 2
        else:
            # 默认屏幕中心（x始终为0.5，y可能因视角变化）
            player_center_x = 0.5
            player_center_y = 0.5  # 可根据实际情况调整默认y值

        # 处理目标位置
        x1, y1, x2, y2 = target.bbox
        target_center_x = (x1 + x2) / 2
        target_center_y = (y1 + y2) / 2

        # 计算相对方向和距离
        dx = target_center_x - player_center_x
        dy = target_center_y - player_center_y
        distance = np.sqrt(dx ** 2 + dy ** 2)

        # 归一化方向向量
        if distance > 0:
            dx_normalized = dx / distance
            dy_normalized = dy / distance
        else:
            dx_normalized = 0
            dy_normalized = 0

        # 计算持续时间（距离越大，时间越长）
        duration = int(self.min_duration + (self.max_duration - self.min_duration) * min(1.0, distance / self.max_distance))

        # 动作平滑处理（保留原有逻辑）
        if self.last_action and random.random() < 0.3:
            prev_dx = self.last_action.get('params', {}).get('dx', dx_normalized)
            prev_dy = self.last_action.get('params', {}).get('dy', dy_normalized)
            alpha = 0.4
            dx_final = alpha * dx_normalized + (1 - alpha) * prev_dx
            dy_final = alpha * dy_normalized + (1 - alpha) * prev_dy
            dx_final = max(-1.0, min(1.0, dx_final))
            dy_final = max(-1.0, min(1.0, dy_final))
        else:
            dx_final = dx_normalized
            dy_final = dy_normalized

        # 更新动作记录
        self.last_action = {
            'params': {
                'dx': dx_final,
                'dy': dy_final
            },
            'duration': duration
        }

        # 生成动作
        return self.generate_helper.get_move_action(
            dx=dx_final,
            dy=dy_final,
            duration=duration
        )

    def handle_lost_target(self, player: Optional[DetectionResult] = None) -> dict:
        """目标丢失处理逻辑，执行扇形扫描

        Args:
            player: 玩家角色对象，默认为None
        """
        # 使用传入的玩家位置或默认屏幕中心
        if player:
            x1, y1, x2, y2 = player.bbox
            center_x = (x1 + x2) / 2
            center_y = (y1 + y2) / 2
        else:
            # 默认屏幕中心
            center_x = 0.5
            center_y = 0.5  # 可根据实际情况调整默认y值

        # 执行扇形扫描
        scan_angle = np.linspace(-np.pi / 3, np.pi / 3, 5)  # 60度扇形
        current_angle = np.arctan2(center_y - 0.5, center_x - 0.5)

        # 随机选择扫描方向
        angle = current_angle + random.choice(scan_angle)
        dx = np.cos(angle) * 0.8  # 加强搜索力度
        dy = np.sin(angle) * 0.8

        return self.generate_helper.get_view_action(
            dx=max(-1.0, min(1.0, dx)),
            dy=max(-1.0, min(1.0, dy)),
            duration=600
        )
