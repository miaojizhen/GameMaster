from queue import PriorityQueue
from typing import Optional, List
import random
import numpy as np

from cfg.yolo import signpost
from core.data.obs_data import DetectionResult, ObsData
from core.helper.target_tracker import TargetTracker
from core.helper.generate_helper import GenerateHelper
from utils import GameLogger


class SearchTarget:
    """
    副本场景中的目标搜索类
    负责在游戏副本中寻找特定目标，如机关、宝箱、NPC等
    """

    def __init__(self, device_id: str):
        self.last_distance = None
        self.device_id = device_id
        self.logger = GameLogger("SearchTarget")
        self.target_tracker = TargetTracker(device_id)
        self.generate_helper = GenerateHelper()

        # 搜索状态
        self.search_target_class = None
        self.search_target_flag = None
        self.is_searching = False
        self.search_attempts = 0
        self.max_search_attempts = 200  # 增加最大尝试次数

        # 探索相关状态
        self.last_move_direction = None  # 上一次移动的方向
        self.move_attempts_in_direction = 0  # 在同一方向上的移动尝试次数
        self.last_walkable_distances = None  # 上一次的可行走距离
        self.direction_effectiveness = {}  # 方向有效性记录
        self.failed_directions = []  # 导致失败的方向
        self.successful_directions = []  # 成功的方向
        self.direction_history = []  # 记录探索方向历史
        self.last_dx = 0.0  # 上一次的 dx 值
        self.last_dy = 0.0  # 上一次的 dy 值
        self.scan_progress = 0  # 扫描进度
        self.scan_angles = [0, 60, 120, 180, 240, 300]  # 扫描角度
        self.should_scan = False  # 是否应该扫描
        self.scan_attempts = 0  # 扫描尝试次数

    def start_search(self, target_class: str, flag_class: Optional[str] = None) -> None:
        """
        开始搜索目标
        
        Args:
            target_class: 要搜索的目标类别名
            flag_class: 目标已找到的标志类别名（可选）
        """
        self.search_target_class = target_class
        self.search_target_flag = flag_class
        self.is_searching = True
        self.search_attempts = 0

        # 重置探索状态
        self.last_move_direction = None
        self.move_attempts_in_direction = 0
        self.last_walkable_distances = None
        self.direction_effectiveness = {}
        self.failed_directions = []
        self.successful_directions = []
        self.direction_history = []
        self.scan_progress = 0
        self.should_scan = False
        self.scan_attempts = 0

        self.logger.info(f"开始搜索目标: {target_class}, 完成标志: {flag_class}")

    def stop_search(self) -> None:
        """停止搜索"""
        self.is_searching = False
        self.search_target_class = None
        self.search_target_flag = None
        self.search_attempts = 0
        self.logger.info("停止搜索目标")

    def search_target(self, target_class: str, obs_data: ObsData, flag_class: Optional[str] = None) -> dict:
        """
        对外提供的统一搜索接口
        
        Args:
            target_class: 要搜索的目标类别名
            obs_data: 观测数据
            flag_class: 目标已找到的标志类别名（可选）
            
        Returns:
            动作字典
        """
        # 如果当前没有在搜索目标或者搜索的目标不同，则开始新的搜索
        if not self.is_searching or self.search_target_class != target_class:
            self.start_search(target_class, flag_class)

        self.logger.debug(f"正在搜索目标: {target_class}, 尝试次数: {self.search_attempts}")
        # 处理搜索逻辑
        return self.process_search(obs_data)

    def _update_direction_effectiveness(self, direction_idx: int, walkable_distances: List[int]):
        """
        更新方向有效性
        
        Args:
            direction_idx: 方向索引
            walkable_distances: 当前可行走距离
        """
        if self.last_walkable_distances is None:
            self.last_walkable_distances = walkable_distances.copy()
            return

        # 使用相对变化率代替绝对变化量
        current_distance = walkable_distances[direction_idx]
        last_distance = self.last_walkable_distances[direction_idx]

        # 计算相对变化率
        if last_distance > 0:
            relative_change = abs((current_distance - last_distance) / last_distance)
        else:
            relative_change = float('inf') if current_distance > 0 else 0

        # 如果相对变化小于2%，则认为该方向无效
        if relative_change < 0.02:
            self.direction_effectiveness[direction_idx] = self.direction_effectiveness.get(direction_idx, 0) + 1
            self.logger.debug(
                f"方向 {direction_idx} 相对变化率: {relative_change:.4f}, 无效次数: {self.direction_effectiveness[direction_idx]}")
        else:
            # 如果有明显变化，则重置该方向的无效计数
            self.direction_effectiveness[direction_idx] = max(0, self.direction_effectiveness.get(direction_idx, 0) - 1)
            self.logger.debug(f"方向 {direction_idx} 相对变化率: {relative_change:.4f}")

        self.last_walkable_distances = walkable_distances.copy()

    def _calculate_direction_preferences(self, walkable_distances: List[int]) -> List[tuple]:
        """
        根据可行走距离和历史信息计算方向偏好
        
        Args:
            walkable_distances: 可行走方向的距离数组
            
        Returns:
            带权重的方向列表 [(direction_index, weight), ...]
        """
        if not walkable_distances:
            self.logger.warning("没有可行走方向信息")
            return []

        result = []
        for idx, distance in enumerate(walkable_distances):
            # 距离有效性判定
            if distance <= 25:
                self.logger.debug(f"方向 {idx} 距离过小: {distance}")
                continue

            # 基础权重：距离值
            base_weight = distance

            # 检查方向有效性（如果一个方向尝试多次但没有明显变化，则降低权重）
            effectiveness_penalty = 1.0
            if self.direction_effectiveness.get(idx, 0) > 2:  # 如果该方向已经无效超过2次
                effectiveness_penalty = max(0.2, 0.8 ** self.direction_effectiveness.get(idx, 0))  # 指数级降低权重
                self.logger.debug(f"方向 {idx} 已被标记为无效，降低权重")

            # 避免已知失败方向
            failure_penalty = 0.4 if idx in self.failed_directions else 1.0

            # 偏向成功方向
            success_bonus = 1.5 if idx in self.successful_directions else 1.0

            # 增加对历史方向的惩罚，避免频繁选择相同方向
            history_penalty = 0.6 if idx in self.direction_history[-5:] else 0.9  # 近期方向惩罚，远期方向仅轻微惩罚

            # 根据可行走距离调整历史惩罚
            if distance > 50:
                history_penalty = max(0.7, history_penalty)  # 长距离方向降低历史惩罚

            # 添加随机扰动，模拟人类决策的不确定性 (±20%)
            random_factor = random.uniform(0.8, 1.2)

            # 动态调整成功方向奖励
            if idx in self.successful_directions and distance > 50:
                success_bonus *= 1.2  # 长距离成功方向给予额外奖励

            total_weight = (base_weight * effectiveness_penalty * failure_penalty *
                            success_bonus * random_factor * history_penalty)
            result.append((idx, total_weight))
            self.logger.debug(f"方向 {idx} 权重计算: 基础权重={base_weight}, "
                              f"有效性惩罚={effectiveness_penalty}, 失败惩罚={failure_penalty}, "
                              f"成功奖励={success_bonus}, 随机因子={random_factor}, "
                              f"历史惩罚={history_penalty}, 总权重={total_weight}")

        # 按权重排序
        result.sort(key=lambda x: x[1], reverse=True)
        self.logger.debug(f"方向权重排序结果: {result}")
        return result

    def _generate_move_action_by_direction(self, direction_idx: int) -> dict:
        """
        根据方向索引生成移动动作，添加随机扰动模拟人类操作
        
        Args:
            direction_idx: 方向索引
            
        Returns:
            动作字典
        """
        from cfg import directions

        if direction_idx < 0 or direction_idx >= len(directions):
            self.logger.warning(f"无效的方向索引: {direction_idx}")
            return self.generate_helper.generate_default_action()

        dx, dy = directions[direction_idx]

        # {{ 修改1 }}：根据方向权重动态调整扰动范围
        weight = 0.1
        if self.last_move_direction is not None and self.last_move_direction == direction_idx:
            weight = 0.05  # 连续相同方向减少扰动
        dx += random.uniform(-weight, weight)
        dy += random.uniform(-weight, weight)

        # {{ 修改2 }}：动态调整持续时间
        duration = 0
        if direction_idx in self.direction_history[-2:]:
            duration = random.randint(400, 600)  # 近期方向缩短持续时间
        else:
            duration = random.randint(800, 1200)  # 新方向增加持续时间

        # {{ 修改3 }}：增加方向稳定性
        if self.last_move_direction is not None:
            stability_factor = 0.9 if self.last_move_direction == direction_idx else 0.95
            dx = dx * stability_factor + self.last_dx * (1 - stability_factor)
            dy = dy * stability_factor + self.last_dy * (1 - stability_factor)

        self.last_dx, self.last_dy = dx, dy  # 记录上一次的dx/dy

        # 限制范围
        dx = max(-1.0, min(1.0, dx))
        dy = max(-1.0, min(1.0, dy))

        self.logger.debug(f"生成移动动作: 方向={direction_idx}, dx={dx:.2f}, dy={dy:.2f}, 持续时间={duration}")

        return self.generate_helper.get_move_action(dx, dy, duration)

    def _get_horizontal_scan_action(self) -> dict:
        """
        执行水平扫描，添加随机扰动
        
        Returns:
            视角调整动作
        """
        # 只进行水平扫描，角度为 [-45, 0, 45, 90, 135, 180]
        angles = [-30, 0, 30]  # 将扫描角度从6个减少为3个，提高扫描效率

        if self.scan_progress >= len(angles):
            # 扫描完成
            self.scan_progress = 0
            self.should_scan = False
            self.logger.debug("水平扫描完成")
            return {}

        angle_deg = angles[self.scan_progress]
        angle_rad = np.radians(angle_deg)

        # 添加随机扰动到角度上
        angle_rad += random.uniform(-0.05, 0.05)
        dx = np.cos(angle_rad) * random.uniform(0.85, 0.95)  # 提高移动幅度的稳定性
        dy = np.sin(angle_rad) * random.uniform(0.05, 0.15)  # 进一步限制垂直方向移动

        # 随机化持续时间
        duration = random.randint(300, 500)

        self.scan_progress += 1
        self.logger.debug(f"执行水平扫描: 角度={angle_deg}, dx={dx:.2f}, dy={dy:.2f}, 持续时间={duration}")

        return self.generate_helper.get_view_action(
            dx=max(-1.0, min(1.0, dx)),
            dy=max(-1.0, min(1.0, dy)),
            duration=duration
        )

    def process_search(self, obs_data: ObsData) -> dict:
        """
        处理目标搜索逻辑
        
        Args:
            obs_data: 观测数据
            
        Returns:
            动作字典
        """
        if not self.is_searching:
            self.logger.debug("未在搜索状态，返回默认动作")
            return self.generate_helper.generate_default_action()

        self.search_attempts += 1

        # 检查是否超过最大尝试次数
        if self.search_attempts > self.max_search_attempts:
            self.logger.warning(f"搜索目标 {self.search_target_class} 超过最大尝试次数 {self.max_search_attempts}")
            self.stop_search()
            return self.generate_helper.generate_default_action()

        # 查找路标相关类'路标北','路标东','路标南','路标西','路标东南','路标东北','路标西南','路标西北'
        signpost_classes = signpost
        signpost_common = next((c for c in obs_data.commons if c.class_name in signpost_classes), None)

        # 如果找到了路标，优先处理路标
        if signpost_common is not None:
            self.logger.info(f"找到路标: {signpost_common.class_name}，优先处理")
            # 根据路标指示方向前进
            action = self._generate_signpost_action(signpost_common)
            self.logger.debug(f"生成路标动作: {action}")
            return action

        # 查找目标和标志
        target_common = next((c for c in obs_data.commons if c.class_name == self.search_target_class), None)
        flag_common = None
        if self.search_target_flag:
            flag_common = next((c for c in obs_data.commons if c.class_name == self.search_target_flag), None)

        # 如果找到了标志，说明目标已完成
        if flag_common is not None:
            self.logger.info(f"找到目标完成标志: {self.search_target_flag}")
            self.stop_search()
            action = self.generate_helper.get_common_action(flag_common)
            self.logger.debug(f"生成目标完成标志动作: {action}")
            return action

        # 如果找到了目标，追踪它
        if target_common is not None:
            self.logger.info(f"找到目标: {self.search_target_class}")
            player = next((c for c in obs_data.commons if c.class_name == '角色'), None)
            action = self.target_tracker.generate_tracking_action(target_common, player)
            self.logger.debug(f"生成追踪目标动作: {action}")
            return action

        # 决定是移动还是扫描
        return self._decide_move_or_scan(obs_data)

    def _decide_move_or_scan(self, obs_data: ObsData) -> dict:
        """
        决定是移动还是扫描
        
        Args:
            obs_data: 观测数据
            
        Returns:
            动作字典
        """
        # 获取可行走方向信息
        walkable_distances = getattr(obs_data, 'walkable_directions', None)
        if not walkable_distances:
            self.logger.warning("没有可行走方向信息，执行默认动作")
            # 如果没有可行走方向信息，使用默认探索
            return self.generate_helper.generate_default_action()

        # 更新方向有效性
        if self.last_move_direction is not None:
            self._update_direction_effectiveness(self.last_move_direction, walkable_distances)

        # 每10次移动后扫描一次（原为每7次），或者当需要扫描时进行扫描
        if self.should_scan or self.search_attempts % 15 == 14:  # {{ 修改1 }}：将扫描频率从每10次移动调整为每15次
            self.should_scan = True
            self.logger.debug("执行扫描动作")
            return self._get_horizontal_scan_action()

        # 计算方向偏好
        weighted_directions = self._calculate_direction_preferences(walkable_distances)

        if not weighted_directions:
            self.logger.warning("没有有效的移动方向，执行默认动作")
            return self.generate_helper.generate_default_action()

        # 选择方向的策略：
        # 1. 如果当前方向仍然有效（距离变化明显），则继续使用当前方向
        # 2. 否则选择权重最高的新方向
        direction_idx = None
        if (self.last_move_direction is not None and
                self.last_walkable_distances is not None and
                len(self.direction_effectiveness.get(self.last_move_direction, [])) <= 2):  # 当前方向仍然有效
            # 检查当前方向是否仍然在可选方向中
            for idx, _ in weighted_directions:
                if idx == self.last_move_direction:
                    direction_idx = idx
                    break

        # 如果当前方向不再有效或不在可选方向中，则选择新的方向
        if direction_idx is None:
            direction_idx = weighted_directions[0][0]

        # 如果连续在同一个方向上移动多次，可能需要重新评估
        if self.last_move_direction == direction_idx:
            self.move_attempts_in_direction += 1
            self.logger.debug(f"在方向 {direction_idx} 上连续移动次数: {self.move_attempts_in_direction}")
            if self.move_attempts_in_direction > 4:  # 增加连续移动次数阈值（原为3）
                # 强制进行扫描以重新定位
                self.should_scan = True
                self.move_attempts_in_direction = 0
                self.logger.debug("同一方向移动次数过多，强制扫描")
                return self._get_horizontal_scan_action()
        else:
            self.last_move_direction = direction_idx
            self.move_attempts_in_direction = 1
            self.logger.debug(f"切换到新方向: {direction_idx}")

        # 记录探索方向
        self.direction_history.append(direction_idx)
        if len(self.direction_history) > 10:  # 限制记录长度
            self.direction_history.pop(0)

        # 生成移动动作
        move_action = self._generate_move_action_by_direction(direction_idx)

        # 记录这个方向为已尝试
        if direction_idx not in self.successful_directions and direction_idx not in self.failed_directions:
            self.successful_directions.append(direction_idx)
            if len(self.successful_directions) > 10:
                self.successful_directions.pop(0)

        self.logger.debug(f"执行移动动作: 方向={direction_idx}")
        return move_action

    def _generate_signpost_action(self, signpost_common: DetectionResult) -> dict:
        """
        根据路标指示方向生成移动动作
        
        Args:
            signpost_common: 路标检测结果
            
        Returns:
            移动动作字典
        """
        # 定义路标到方向的映射
        signpost_directions = {
            '路标北': (0, -1),
            '路标东北': (1, -1),
            '路标东': (1, 0),
            '路标东南': (1, 1),
            '路标南': (0, 1),
            '路标西南': (-1, 1),
            '路标西': (-1, 0),
            '路标西北': (-1, -1)
        }

        # 获取路标指示的方向
        direction = signpost_directions.get(signpost_common.class_name, (0, -1))  # 默认向前
        dx, dy = direction

        # 添加随机扰动，模拟人类操作
        dx += random.uniform(-0.1, 0.1)
        dy += random.uniform(-0.1, 0.1)

        # 限制范围
        dx = max(-1.0, min(1.0, dx))
        dy = max(-1.0, min(1.0, dy))

        # 设置持续时间
        duration = random.randint(800, 1200)

        # 检查是否卡死（仅对“路标西”进行特殊处理）
        if signpost_common.class_name == '路标西':
            if self._is_stuck():
                self.logger.info("检测到卡死状态，尝试其他方向移动")
                return self._escape_stuck_state()

        self.logger.debug(
            f"生成路标动作: 路标={signpost_common.class_name}, dx={dx:.2f}, dy={dy:.2f}, 持续时间={duration}")

        return self.generate_helper.get_move_action(dx, dy, duration)

    def _is_stuck(self) -> bool:
        """检查是否处于卡死状态"""
        # 如果连续多次尝试往西移动但距离无变化，则认为卡死
        if self.last_distance is None:
            self.last_distance = self._get_current_distance()  # 使用实际距离初始化
            return False

        current_distance = self._get_current_distance()
        distance_change = abs(current_distance - self.last_distance)

        # 根据距离变化幅度判断卡死状态
        if distance_change < 5:  # 距离变化小于5认为卡死
            self.stuck_count += 1
        else:
            self.stuck_count = max(0, self.stuck_count - 1)  # 稳定性优化：有明显移动时减少卡死计数

        self.last_distance = current_distance
        return self.stuck_count > 8  # 将卡死判定从5次增加到8次

    def _escape_stuck_state(self) -> dict:
        """尝试其他方向移动以脱离卡死状态"""
        # 增加更多可能的脱困方向，并采用权重选择机制
        escape_directions = [
            (1, 0),  # 东
            (0, 1),  # 南
            (-1, 0),  # 西
            (1, 1),  # 东南
            (-1, 1),  # 西南
            (0, -1)  # 北
        ]

        # 权重选择：优先选择与当前方向相反的方向
        weights = [1, 1, 3, 1, 2, 1]  # 与当前方向相反的方向权重更高

        # 使用加权随机选择
        direction = random.choices(escape_directions, weights=weights, k=1)[0]
        dx, dy = direction

        # 减少扰动范围，提高方向准确性
        dx += random.uniform(-0.05, 0.05)
        dy += random.uniform(-0.05, 0.05)

        # 适当延长移动时间
        duration = random.randint(600, 800)  # 适当延长移动时间

        self.logger.info(f"尝试脱离卡死状态，移动方向: dx={dx:.2f}, dy={dy:.2f}, 持续时间={duration}")
        return self.generate_helper.get_move_action(dx, dy, duration)

    def _get_current_distance(self) -> int:
        """获取当前距离（示例实现，具体实现需根据实际情况调整）"""
        # 这里只是一个示例实现，实际应根据游戏中的距离信息获取
        return 100  # 示例距离

    def is_target_found(self, obs_data: ObsData) -> bool:
        """
        检查目标是否已找到
        
        Args:
            obs_data: 观测数据
            
        Returns:
            bool: 是否找到目标
        """
        if not self.search_target_class:
            return False

        target_common = next((c for c in obs_data.commons if c.class_name == self.search_target_class), None)
        found = target_common is not None
        if found:
            self.logger.debug(f"目标已找到: {self.search_target_class}")
        return found

    def is_search_completed(self, obs_data: ObsData) -> bool:
        """
        检查搜索是否已完成（找到目标标志）
        
        Args:
            obs_data: 观测数据
            
        Returns:
            bool: 搜索是否已完成
        """
        if not self.search_target_flag:
            return False

        flag_common = next((c for c in obs_data.commons if c.class_name == self.search_target_flag), None)
        completed = flag_common is not None
        if completed:
            self.logger.debug(f"搜索已完成，找到标志: {self.search_target_flag}")
        return completed

    def _a_star_pathfinding(self, start, goal, walkable_distances):
        """
        使用A*算法进行路径寻找
        
        Args:
            start: 起点坐标
            goal: 终点坐标
            walkable_distances: 可行走距离数组
            
        Returns:
            list: 最优路径（节点列表）
        """
        # 基于实际可行走信息构建地图
        # 根据walkable_distances动态构建可行走区域
        walkable_area = {}
        for idx, distance in enumerate(walkable_distances):
            if distance > 25:  # 可行走的阈值
                # 将方向索引转换为坐标（假设8方向索引对应3x3网格）
                x, y = idx % 3 - 1, idx // 3 - 1
                walkable_area[(x, y)] = distance

        # 优化启发函数，考虑距离因素
        def weighted_heuristic(a, b):
            base = abs(a[0] - b[0]) + abs(a[1] - b[1])  # 曼哈顿距离
            # 根据可行走距离调整启发值
            if a in walkable_area:
                distance = walkable_area[a]
                # 距离越远，权重越低
                distance_factor = max(0.5, 1.0 / (distance / 50.0 + 0.5))
                return base * distance_factor
            return base * 1.5  # 未知区域给予较高代价

        # 地图大小根据可行走信息动态调整
        map_size = (3, 3)  # 简化为3x3局部地图

        # 初始化开放列表和关闭列表
        open_list = PriorityQueue()
        open_list.put((0, start))
        came_from = {}
        g_score = {start: 0}
        f_score = {start: weighted_heuristic(start, goal)}

        while not open_list.empty():
            _, current = open_list.get()

            if current == goal:
                return self._reconstruct_path(came_from, current)

            for neighbor in self._get_neighbors(current, map_size):
                # 根据可行走距离调整移动代价
                move_cost = 1.0
                if neighbor in walkable_area:
                    distance = walkable_area[neighbor]
                    move_cost = max(0.5, 1.0 / (distance / 50.0 + 0.5))  # 距离越远，代价越低
                else:
                    move_cost = 1.5  # 不可行走区域给予更高代价

                tentative_g_score = g_score[current] + move_cost

                if neighbor not in g_score or tentative_g_score < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g_score
                    f_score[neighbor] = tentative_g_score + weighted_heuristic(neighbor, goal)
                    open_list.put((f_score[neighbor], neighbor))

        return []  # 如果没有找到路径，返回空列表

    def _heuristic(self, a, b):
        """曼哈顿距离启发函数"""
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def _distance(self, a, b):
        """两点间距离"""
        return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5

    def _get_neighbors(self, pos, map_size):
        """获取邻居节点"""
        neighbors = []
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nx, ny = pos[0] + dx, pos[1] + dy
            if 0 <= nx < map_size[0] and 0 <= ny < map_size[1]:
                neighbors.append((nx, ny))
        return neighbors

    def _reconstruct_path(self, came_from, current):
        """重建路径"""
        path = [current]
        while current in came_from:
            current = came_from[current]
            path.insert(0, current)
        return path
