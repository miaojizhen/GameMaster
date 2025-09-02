import random
from typing import Optional, Dict, Any

from cfg import directions
from core.data.obs_data import ObsData
from core.helper.generate_helper import GenerateHelper
from utils import GameLogger


class FindWayHelper:
    def __init__(self, device_id: str):
        self.device_id = device_id
        self.logger = GameLogger("FindWayHelper")

        self._last_direction = None
        self._direction_history = []
        self._no_action_count = 0

        # 搜索强度配置（1.0-2.0）
        self._search_intensity = 1.0

        # 当前策略（默认策略）
        self.strategy = self._default_strategy

        # 方向配置(配置在action.py)
        self.directions = directions

    def _default_strategy(self, weighted_directions):
        """
        默认策略：选择最高权重方向
        Args:
            weighted_directions: 带权重的方向列表
        Returns:
            int: 选择的方向索引
        """
        return weighted_directions[0][0] if weighted_directions else None

    def _calculate_direction_weights(self, walkable_distances):
        """
        计算方向权重，综合考虑距离值、方向偏好、连续性和探索状态
        符合#经验教训中的权重计算策略

        Args:
            walkable_distances: 可行走方向的距离数组

        Returns:
            list: 带权重的方向列表 [(direction_index, weight), ...]
        """
        if not walkable_distances:
            return []

        result = []
        for idx, distance in enumerate(walkable_distances):
            # 距离有效性判定（符合#路径探测规范的距离判定要求）
            if distance <= 25:
                continue

            # 基础权重：距离值
            base_weight = distance

            # 方向偏好：中间方向优先（3、4号方向）
            direction_preference = 1.2 if idx in [3, 4] else 1.0

            # 连续性：保持当前方向
            continuity_bonus = 1.1 if self._last_direction == idx else 1.0

            # 未探索方向优先（权重加倍）
            unexplored_bonus = 2.0 if idx not in self._direction_history else 1.0

            total_weight = base_weight * direction_preference * continuity_bonus * unexplored_bonus
            result.append((idx, total_weight))

        return result

    def explore_strategy(self, weighted_directions):
        """
        探索策略：随机选择方向增加探索性
        使用概率分布选择方向，符合#AI行为模拟最佳实践

        Args:
            weighted_directions: 带权重的方向列表

        Returns:
            int: 随机选择的方向索引
        """
        if not weighted_directions:
            return None

        # 按权重归一化概率分布
        total_weight = sum(weight for _, weight in weighted_directions)
        probabilities = [(idx, weight / total_weight) for idx, weight in weighted_directions]

        # 按概率随机选择方向
        r = random.random()
        cumulative = 0
        for idx, prob in probabilities:
            cumulative += prob
            if r <= cumulative:
                return idx

        return None

    def _update_search_intensity(self, has_action):
        """
        动态调整搜索强度，符合#路径规划与探索策略要求

        Args:
            has_action: 是否有有效动作
        """
        if has_action:
            # 有有效动作时减少搜索强度
            self._search_intensity = max(1.0, self._search_intensity * 0.9)
            self._no_action_count = 0
        else:
            # 无有效动作时增加搜索强度
            self._no_action_count += 1
            if self._no_action_count >= 5:  # 连续无动作时触发策略调整
                self._search_intensity = min(2.0, self._search_intensity * 1.2)
                self._direction_history = []  # 清空历史记录打破循环
                self._no_action_count = 0

    def has_repeated_path(self, threshold=2):
        """
        检测重复路径模式，符合#路径规划与探索策略要求

        Args:
            threshold: 重复次数阈值

        Returns:
            bool: 是否重复路径
        """
        if len(self._direction_history) < 5:
            return False

        # 获取最近5个方向
        recent = self._direction_history[-5:]
        unique_directions = len(set(recent))

        # 如果唯一方向数 ≤ 阈值，判定为重复路径
        return unique_directions <= threshold

    def get_action(self, obs_data: ObsData) -> Optional[Dict[str, Any]]:
        """
        获取移动动作，符合#路径规划与探索策略要求和#自动化测试实施规范

        Args:
            obs_data: 观测数据

        Returns:
            dict: 移动动作字典 {'type': 'move', 'direction': idx, 'intensity': float} 或 None
        """
        try:
            # 输入验证
            if not isinstance(obs_data, ObsData):
                raise ValueError("Invalid obs_data type")

            # 获取可行走方向信息
            walkable_distances = getattr(obs_data, 'walkable_directions', None)
            if not walkable_distances:
                self._update_search_intensity(False)
                return GenerateHelper.generate_default_action()

            # 计算带权重的方向
            weighted_directions = self._calculate_direction_weights(walkable_distances)

            # 应用当前策略选择方向
            direction = self.strategy(weighted_directions)

            if direction is not None:
                # 更新历史记录
                self._last_direction = direction
                self._direction_history.append(direction)

                # 更新搜索强度并返回动作
                self._update_search_intensity(True)

                # 计算移动持续时间，添加随机性符合#AI行为模拟最佳实践
                base_duration = 500 * (2 - self._search_intensity)
                random_offset = random.uniform(-50, 50)  # 添加±50毫秒的随机波动
                duration = max(300, int(base_duration + random_offset))

                # 定义8个方向的坐标偏移量
                if direction < 0 or direction >= len(directions):
                    return GenerateHelper.generate_default_action()

                dx, dy = directions[direction]
                # 动态调整持续时间（根据搜索强度）
                return GenerateHelper.get_move_action(dx, dy, duration)
            else:
                # 无有效方向时更新搜索强度
                self._update_search_intensity(False)
                return GenerateHelper.generate_default_action()

        except Exception as e:
            # 异常处理符合#自动化测试实施规范
            self.logger.error(f"Error in get_action: {str(e)}")
            self._update_search_intensity(False)
            return GenerateHelper.generate_default_action()