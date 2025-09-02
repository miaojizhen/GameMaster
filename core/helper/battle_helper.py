from cfg.skill import COMMON_ORDER
from core.data.obs_data import ObsData
from core.data.scene_data import SCENE_TYPES
from core.helper.generate_helper import GenerateHelper
from utils import GameLogger


class BattleHelper:
    def __init__(self, device_id: str):
        self.device_id = device_id
        self.logger = GameLogger("BattleHelper")

    def simple_battle_decision(self, obs_data: ObsData) -> dict:
        commons = obs_data.commons
        fix_actions = obs_data.fixActions
        skills = obs_data.skills
        target = next((c for c in commons if c.class_name == '解锁'), None)
        if target is None:
            # 锁定目标
            lock_skill = next((s for s in fix_actions if s.class_name == '锁定'), None)
            if lock_skill is not None:
                return GenerateHelper.get_fix_skill_action(lock_skill)
        # 使用技能
        # 1. 如果skills有数据，根据COMMON_ORDER优先级选择技能
        if skills:
            for skill_type in COMMON_ORDER:
                selected_skill = next((s for s in skills if s.class_name == skill_type), None)
                if selected_skill:
                    return GenerateHelper.get_skill_action(selected_skill)

        # 2. 如果没有可用技能，使用fix_actions的攻击技能
        attack_action = next((a for a in fix_actions if a.class_name == '攻击'), None)
        if attack_action:
            return GenerateHelper.get_fix_skill_action(attack_action)

        return {}


    def need_combat(self, obs_data: ObsData) -> bool:
        """
        判断是否需要战斗
        """
        #判断是否有解锁
        locked = next((c for c in obs_data.commons if c.class_name == '解锁'), None)
        if locked:
            return True
        #判断是否怪物
        monster = next((c for c in obs_data.commons if c.class_name == '怪物'), None)
        if monster:
            return True
        #判断地图怪物是否大于0
        scene_type = obs_data.scene_context.scene_type
        if obs_data.monster_count > 0 and scene_type == SCENE_TYPES.get('dungeon'):
            return True
        return False
