from typing import  Any

from cfg import ActionConfig
from core.data.data_process import DataProcess
from core.data.dungeon_data import  DungeonData
from core.data.obs_data import ObsData
from core.helper.battle_helper import BattleHelper
from core.helper.exec_helper import ExecHelper
from core.helper.findway_helper import FindWayHelper
from core.helper.generate_helper import GenerateHelper
from core.helper.quest_helper import QuestHelper
from core.helper.search_target import SearchTarget
from utils.logger import GameLogger
from utils.event_bus import EventBus, WORKING_STATE_CHANGED


class DungeonDecision:
    """副本场景专用决策类"""

    def __init__(self, device_id: str, data_processor: DataProcess):
        self.dungeon_step = None
        self.logger = GameLogger(f"DungeonDecision-{device_id}")
        self.device_id = device_id
        self.data_process = data_processor
        self.config = ActionConfig()
        self.generate_helper = GenerateHelper()
        # 战斗执行
        self.battle_executor = BattleHelper(device_id)
        # 初始化路径规划器
        self.path_finder = FindWayHelper(device_id)
        # 任务助手
        self.quest_helper = QuestHelper(device_id, data_processor)
        # 任务类型，比如寻找机关，清空怪物等
        self.dungeon_data = DungeonData()
        self.search_target_helper = SearchTarget(device_id)
        # 添加事件监听
        self.event_bus = EventBus()
        self.is_running = True
        self.event_bus.subscribe(WORKING_STATE_CHANGED, self._on_working_state_changed)
        # 任务导航状态跟踪
        self.last_quest_distance = 0
        self.quest_distance_stagnant_count = 0
        self.min_distance_reached = False
        # 场景稳定性跟踪
        self._consecutive_dungeon_scenes = 0

    def make_dungeon_decision(self, obs_data: ObsData) -> dict[str, Any] | None:
        """
        副本场景专用决策方法，按优先级顺序处理：
        1. 战斗优先
        2. 完成当前dungeon_step
        3. 任务导航
        4. 自动探索
        
        Args:
            obs_data: 观测数据
        Returns:
            包含动作信息的字典
        """
        try:
            # 增强场景稳定性检查，防止因YOLO检测遗漏导致的任务中断
            # 至少需要连续3次检测到副本场景才认为确实处于副本场景中
            if obs_data.scene_context.scene_type == 3:  # dungeon场景
                self._consecutive_dungeon_scenes += 1
            else:
                self._consecutive_dungeon_scenes = 0
                
            # 如果检测到的场景类型不是副本，但之前连续多次是副本场景，则认为是检测误差，继续执行副本逻辑
            if (obs_data.scene_context.scene_type != 3 and 
                self._consecutive_dungeon_scenes >= 3):
                self.logger.debug(f"检测到场景类型不一致，但之前连续 {self._consecutive_dungeon_scenes} 次为副本场景，继续执行副本逻辑")
                # 重置场景类型为副本场景以继续执行副本逻辑
                obs_data_copy = ObsData(
                    scene_context=obs_data.scene_context,
                    hint=obs_data.hint,
                    commons=obs_data.commons,
                    buttons=obs_data.buttons,
                    skills=obs_data.skills,
                    fixActions=obs_data.fixActions,
                    monster_count=obs_data.monster_count,
                    walkable_directions=obs_data.walkable_directions
                )
                obs_data_copy.scene_context.scene_type = 3  # 强制设置为副本场景
                return self._make_dungeon_decision_internal(obs_data_copy)
            
            # 正常处理场景逻辑
            if obs_data.scene_context.scene_type == 3:
                return self._make_dungeon_decision_internal(obs_data)
            else:
                # 不是副本场景，重置计数器
                self._consecutive_dungeon_scenes = 0
                return None
                
        except Exception as e:
            self.logger.error(f"决策过程中发生错误：{e}")
            return GenerateHelper.generate_default_action()
            
    def _make_dungeon_decision_internal(self, obs_data: ObsData) -> dict[str, Any] | None:
        """
        内部副本决策方法，实际执行副本逻辑
        
        Args:
            obs_data: 观测数据
        Returns:
            包含动作信息的字典
        """
        # 1. 战斗优先，无论什么状态都要先处理战斗
        if self.battle_executor.need_combat(obs_data):
            self.logger.debug("检测到战斗需求，进入战斗模式")
            return self._process_combat(obs_data)

        # 2. 处理dungeon_step，如果存在且未完成
        hint = obs_data.hint
        if hint:
            self.dungeon_step = self.dungeon_data.get_step_by_hint(hint, self.dungeon_step)
            
            # 特殊处理清怪任务完成条件
            if (self.dungeon_step and 
                self.dungeon_step.name == "清怪" and 
                hint == "连接下一区域的门已经激活"):
                self.dungeon_step.complete = True
                self.logger.info("清怪任务完成，门已激活")
        
        if self.dungeon_step is not None and not self.dungeon_step.complete:
            self.logger.debug(f"处理副本阶段：{self.dungeon_step.description}")
            action = self.search_target_helper.search_target(
                self.dungeon_step.class_name, 
                obs_data, 
                self.dungeon_step.flag_class_name
            )
            return action

        # 3. 尝试任务导航（仅在没有正在进行的搜索任务时）
        if not self.search_target_helper.is_searching:
            quest_action = self._process_quest_navigation(obs_data)
            if quest_action:
                return quest_action

        # 4. 默认进入自动探索模式
        self.logger.debug("进入自动探索模式")
        return self.path_finder.get_action(obs_data)

    def _on_working_state_changed(self, device_id, is_working):
        """处理工作状态变化事件"""
        if device_id == self.device_id:
            self.is_running = is_working
            self.logger.debug(f"设备 {device_id} 工作状态变更: {'运行中' if is_working else '已停止'}")

    def _process_combat(self, obs_data: ObsData) -> dict[str, Any]:
        """执行战斗逻辑"""
        self.logger.debug("进入战斗模式")
        try:
            # 锁定目标
            fixed_action = obs_data.fixActions
            lock = next((c for c in fixed_action if c.class_name == '锁定'), None)
            locked = next((c for c in fixed_action if c.class_name == '解锁'), None)
            
            if not locked and lock:
                action = self.generate_helper.get_fix_skill_action(lock)
                ExecHelper.execute_action(self.device_id, action)

            # 获取战斗动作
            action = self.battle_executor.simple_battle_decision(obs_data)
            return action

        except Exception as e:
            self.logger.error(f"战斗执行异常：{e}")
            return GenerateHelper.generate_default_action()

    def _process_quest_navigation(self, obs_data: ObsData) -> dict[str, Any]:
        """处理任务导航逻辑"""
        try:
            # 获取任务导航元素
            quest_nav = next((c for c in obs_data.commons if c.class_name == '任务导航'), None)
            if quest_nav is None:
                self.logger.debug("未找到任务导航元素")
                return {}
                
            # 提取导航距离
            current_distance_str = getattr(quest_nav, 'text', '0')
            current_distance = 0
            
            try:
                import re
                distance_match = re.search(r'\d+', current_distance_str)
                if distance_match:
                    current_distance = int(distance_match.group())
            except Exception as e:
                self.logger.warning(f"解析导航距离失败：{e}")
            
            self.logger.debug(f"任务导航 - 当前距离: {current_distance}, 上次距离: {self.last_quest_distance}")
            
            # 检查距离变化
            distance_changed = current_distance != self.last_quest_distance
            
            # 如果距离变小，说明在接近目标
            if current_distance < self.last_quest_distance:
                self.min_distance_reached = False
                
            # 如果距离没有变化，增加计数器
            if not distance_changed:
                self.quest_distance_stagnant_count += 1
            else:
                self.quest_distance_stagnant_count = 0
                
            # 如果连续5次距离没有变化，认为到达目标位置
            reached_target = False
            if self.quest_distance_stagnant_count > 5:
                self.logger.info("连续多次距离无变化，可能已到达任务目标位置")
                reached_target = True
                self.min_distance_reached = True
                self.quest_distance_stagnant_count = 0
            
            # 更新状态
            self.last_quest_distance = current_distance
            
            # 如果任务导航有效（距离在减小）或刚到达目标位置，继续使用任务导航
            if distance_changed or reached_target:
                self.logger.debug(f"执行任务导航动作，距离变化: {distance_changed}, 到达目标: {reached_target}")
                return GenerateHelper.get_common_action(quest_nav)
                
            return {}
            
        except Exception as e:
            self.logger.error(f"任务导航处理异常：{e}")
            return {}

    def reset_quest_navigation(self):
        """重置任务导航状态"""
        self.last_quest_distance = 0
        self.quest_distance_stagnant_count = 0
        self.min_distance_reached = False