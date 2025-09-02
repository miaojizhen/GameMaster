from typing import Dict, Any, List

from core.data.obs_data import FixAction, ObsData
from core.data.tutorial_data import TutorialStep
from core.helper.battle_helper import BattleHelper
from core.helper.explor_helper import ExploreHelper
from core.helper.generate_helper import GenerateHelper
from core.helper.target_tracker import TargetTracker
from utils import GameLogger


class TutorialDecision:
    def __init__(self, device_id: str):
        self.battle_helper = BattleHelper(device_id)
        self.target_tracker = TargetTracker(device_id)
        self.explor_helper = ExploreHelper(device_id)
        self.logger = GameLogger(f"TutorialDecision-{device_id}")



    def make_tutorial_decision(self, obs: ObsData) -> Any | None:
        tutorial_step: TutorialStep = obs.scene_context.metadata.get('tutorial_step')
        fix_actions = obs.fixActions
        if tutorial_step is not None:
            # 处理教程步骤
            self.logger.info(f"处理教程步骤：{tutorial_step}")
            valid_action = tutorial_step.valid_action
            if valid_action == 'fixed_action':
                # 处理固定动作
                return self.get_fixed_action(tutorial_step,fix_actions)
            elif valid_action == 'skill_action':
                # 处理技能动作
                return self.battle_helper.simple_battle_decision( obs)
            elif valid_action == 'find_action':
                # 寻找目标
                return self.make_find_action(tutorial_step, obs)
        return None


    #寻找目标
    def make_find_action(self, tutorial_step: TutorialStep, obs: ObsData):
        target = tutorial_step.class_name[0]
        flag = tutorial_step.class_name[1]
        commons = obs.commons
        
        # 特殊处理：当目标是传送门时，先尝试寻找NPC（传送门通常在NPC附近）
        if target == "传送门":
            npc_common = next((c for c in commons if c.class_name == 'NPC'), None)
            gate = next((c for c in commons if c.class_name == '传送门'), None)
            if gate is not None:
                self.logger.info("传送门目标 - 优先寻找传送门")
                player = next((c for c in commons if c.class_name == '角色'), None)
                # 生成追踪动作朝向NPC，这里可以使用正常幅度的移动
                return self.target_tracker.generate_tracking_action(gate, player)
            if npc_common is not None:
                self.logger.info("传送门目标 - 优先寻找附近的NPC")
                player = next((c for c in commons if c.class_name == '角色'), None)
                # 生成追踪动作朝向NPC，这里可以使用正常幅度的移动
                return self.target_tracker.generate_tracking_action(npc_common, player)
        
        if flag is not None:
            flag_common = next((c for c in commons if c.class_name == flag), None)
        else:
            flag_common = None
        target_common = next((c for c in commons if c.class_name == target), None)

        if flag_common is not None:
            # 找到目标，并且已经接近目标
            return GenerateHelper.get_common_action(flag_common)
        elif target_common is not None:
            # 找到目标，更新追踪器并生成追踪动作
            self.logger.info(f"找到目标：{target}")
            player = next((c for c in commons if c.class_name == '角色'), None)
            # 生成追踪动作
            action = self.target_tracker.generate_tracking_action(target_common, player)
            
            # 如果目标是NPC，重置探索助手以确保后续小幅移动
            if target == "NPC":
                self.explor_helper.reset_strategy()
                
            return action
        else:
            # 没有找到目标，检查是否需要执行丢失处理
            if self.target_tracker.missed_frames > 5:
                # 连续5帧未检测到目标时执行扇形扫描
                return self.target_tracker.handle_lost_target()
            # 使用通用探索策略
            action = self.explor_helper.get_next_action(obs.walkable_directions)
            
            # 如果在寻找NPC，可以使用正常幅度的探索
            # 如果不是在寻找NPC，限制为小幅移动
            if target != "NPC":
                # 限制为小幅移动和视角调整
                if 'params' in action and len(action['params']) >= 3:
                    # 限制移动幅度
                    dx, dy, duration = action['params']
                    # 减小移动幅度和持续时间，使其变为小幅移动
                    dx = dx * 0.5 if abs(dx) > 0.3 else dx
                    dy = dy * 0.5 if abs(dy) > 0.3 else dy
                    duration = min(duration, 400)  # 限制最大持续时间
                    action['params'] = (dx, dy, duration)
                    
            return action

    def get_fixed_action(self, tutorial_step: TutorialStep, fix_actions: List[FixAction]):
        class_names = tutorial_step.class_name
        for class_name in class_names:
            fix_action = next((a for a in fix_actions if a.class_name == class_name), None)
            if fix_action:
                return GenerateHelper.get_fix_skill_action(fix_action)
        return {}