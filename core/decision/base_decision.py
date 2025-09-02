from typing import Dict, Any

from cfg import ActionConfig
from core.data.data_process import DataProcess
from core.data.obs_data import ObsData
from core.data.scene_data import SCENE_TYPES
from core.decision.common_decision import CommonDecision
from core.decision.dungeon_decision import DungeonDecision
from core.decision.login_decision import LoginDecision
from core.decision.prioritize import Prioritize
from core.decision.tutorial_decision import TutorialDecision
from core.helper.battle_helper import BattleHelper
from core.helper.generate_helper import GenerateHelper
from utils.logger import GameLogger


class BaseDecision:
    """决策系统基类，作为所有决策逻辑的入口点"""
    
    def __init__(self, device_id: str, data_processor: DataProcess):
        self.device_id = device_id
        self.data_processor = data_processor
        self.logger = GameLogger(f"Decision-{device_id}")
        self.config = ActionConfig()
        self.click_buttons = self.config.click_buttons
        self.click_commons = self.config.click_commons
        self.pop_common = self.config.pop_common
        # 无动作计数器
        self.no_action_count = 0
        # 场景决策
        self.login_decision = LoginDecision(device_id)
        self.tutorial_decision = TutorialDecision(device_id)
        # 副本场景专用决策器
        self.dungeon_decision = DungeonDecision(device_id, self.data_processor)
        # 通用场景专用决策器
        self.common_decision = CommonDecision(device_id, self.data_processor)
        # 战斗助手
        self.battle_helper = BattleHelper(device_id)


    def make_decision(self, obs_data: ObsData) -> Dict[str, Any]:
        """
        决策入口方法，根据观测数据生成动作
        Args:
            obs_data: 观测数据
        Returns:
            包含动作信息的字典
        """
        # 战斗优先 - 统一战斗检测逻辑
        if self.battle_helper.need_combat(obs_data):
            return self.battle_helper.simple_battle_decision(obs_data)
        # 1. 优先处理逻辑（所有场景通用）
        action = Prioritize.prioritize(obs_data)
        if action is not None:
            self.no_action_count = 0  # 重置无动作计数器
            return action
            
        # 2. 处理场景逻辑
        scene_type = obs_data.scene_context.scene_type
        action = self._handle_scene_logic(scene_type, obs_data)
        if action is not None:
            self.no_action_count = 0  # 重置无动作计数器
            return action
            
        # 3. 处理无动作情况
        return self._handle_no_action(obs_data)

    def _handle_scene_logic(self, scene_type: int, obs_data: ObsData) -> Dict[str, Any] | None:
        """根据场景类型处理特定逻辑"""
        if scene_type == SCENE_TYPES.get('login'):
            return self.login_decision.make_login_decision(obs_data)
        elif scene_type == SCENE_TYPES.get('tutorial'):
            return self.tutorial_decision.make_tutorial_decision(obs_data)
        elif scene_type == SCENE_TYPES.get('dungeon'):
            return self.dungeon_decision.make_dungeon_decision(obs_data)
        else:
            return self.common_decision.make_common_decision(obs_data)

    def _handle_no_action(self,obs_data: ObsData) -> Dict[str, Any]:
        """处理无动作情况"""
        close_action = GenerateHelper.get_close_action(obs_data)
        if close_action :
            return close_action
        self.no_action_count += 1
        self.logger.info(f"无动作，计数器：{self.no_action_count}")
        if self.no_action_count > 20:
            self.no_action_count = 0
            return GenerateHelper.generate_default_action()
        else:
            return {}