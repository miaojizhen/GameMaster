import random
from collections import deque
from typing import Deque, Tuple, List

from cfg import directions
from core.helper.generate_helper import GenerateHelper
from utils import GameLogger


class ExploreHelper:
    def __init__(self,device_id:str,max_cache_size: int = 20):
        self.device_id = device_id
        self.logger = GameLogger("ExploreHelper")
        self.search_steps: Deque[Tuple[float, float, int]] = deque(maxlen=max_cache_size)
        self.search_radius = 0.5  # 初始搜索半径
        self.direction_index = 0  # 当前方向索引
        self.search_pattern = directions  # 初始化螺旋模式
        self.generate_helper = GenerateHelper()

    def get_next_action(self,walkable_directions: List[int]) -> dict:
        """获取下一个探索动作"""
        # 优先使用缓存的探索步骤
        if len(self.search_steps) > 0:
            dx, dy, duration = self.search_steps.popleft()
            # 根据缓存动作生成探索指令
            if random.random() < 0.5:
                action = self.generate_helper.get_move_action(
                    dx=dx, dy=dy, duration=duration
                )
            else:
                action = self.generate_helper.get_view_action(
                    dx=dx, dy=dy, duration=500
                )
            self.logger.info(f"执行缓存探索步骤: {action}")
            return action

        # 根据walkable_directions过滤可行方向
        filtered_directions = [dir for i, dir in enumerate(self.search_pattern) if walkable_directions[i] > 0]
        
        # 如果没有可行方向，使用默认探索动作
        if not filtered_directions:
            self.logger.warning("所有方向均不可行走，使用默认探索动作")
            return self.generate_helper.generate_default_action()

        # 生成新的螺旋探索动作
        if self.direction_index >= len(filtered_directions):
            self.direction_index = 0
            # 多次未找到目标时，增加搜索半径
            self.search_radius = min(2.0, self.search_radius * 1.2)

        dx_dir, dy_dir = filtered_directions[self.direction_index]
        # 计算本次探索参数
        dx = dx_dir * self.search_radius
        dy = dy_dir * self.search_radius
        duration = 600 + int(self.search_radius * 900)
        # 随机选择动作类型并缓存
        if random.random() < 0.5:
            action = self.generate_helper.get_move_action(
                dx=dx, dy=dy, duration=duration
            )
        else:
            action = self.generate_helper.get_view_action(
                dx=dx, dy=dy * 0.5, duration=500
            )
        # 将本次动作加入缓存
        self.search_steps.append((dx, dy, duration))
        self.direction_index += 1

        return action

    def reset_strategy(self) -> None:
        """重置探索策略，通常在发现目标后调用"""
        self.search_steps.clear()
        self.search_radius = 0.5
        self.direction_index = 0

    def update_search_pattern(self, new_pattern: List[Tuple[float, float]]) -> None:
        """动态更新搜索模式
         后续应该添加 可行走方向的参数
        """
        self.search_pattern = new_pattern
        self.direction_index = 0