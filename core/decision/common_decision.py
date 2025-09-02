from typing import Dict, Any, List

from core.data.data_process import DataProcess
from core.data.obs_data import DetectionResult, ObsData
from core.helper.battle_helper import BattleHelper
from core.helper.exec_helper import ExecHelper
from core.helper.generate_helper import GenerateHelper
from core.helper.quest_helper import QuestHelper
from utils import GameLogger


class CommonDecision:
    def __init__(self, device_id: str, date_processor: DataProcess):
        self.device_id = device_id
        self.generate_helper = GenerateHelper()
        self.logger = GameLogger("CommonDecision")
        self.data_process = date_processor
        self.battle_helper = BattleHelper(device_id)
        self.quest_helper = QuestHelper(device_id,date_processor)

    def make_common_decision(self, obs_data: ObsData) -> Any | None:
        """
       根据场景上下文，返回一个动作
       执行顺序：1.战斗，2，任务，3，page
       """
        commons = obs_data.commons
        # 检查是否在战斗
        if self.battle_helper.need_combat(obs_data):
            return self.battle_helper.simple_battle_decision(obs_data)
        quest_nav = next((c for c in commons if c.class_name == '任务导航'), None)
        if quest_nav:
            self.logger.debug(f"检测到任务导航，执行任务逻辑")
            ExecHelper.execute_action(self.device_id, GenerateHelper.get_common_action(quest_nav))
            return self.quest_helper.start_quest()
        # 检查页面
        page = next((c for c in commons if c.class_name == '页面标签'), None)
        if page is not None:
            self.logger.debug(f"检测到页面标签，执行页面逻辑")
            if page.text == '技能':
                return self.process_skill_page(commons)
            if page.text in ["宠物", "宠物?"]:
                return self.process_pet_page(obs_data)
            if page.text == '坐骑':
                return self.process_ride_page(obs_data)
            if page.text in ['铁匠铺', '副本','设置']:
                # 直接关闭，不处理
                return GenerateHelper.get_close_action(obs_data)
            if page.text == '角色':
                return self.process_role_page(obs_data)

            #关闭页面
            return GenerateHelper.get_close_action(obs_data)

        return None

    def process_role_page(self, obs_data: ObsData) -> dict:
        commons = obs_data.commons
        if commons :
            upgrade = next((c for c in commons if c.class_name == '提升'), None)
            if upgrade is not None:
                return GenerateHelper.get_common_action(upgrade)
        return GenerateHelper.get_close_action(obs_data)
    def process_ride_page(self, obs_data: ObsData) -> dict:
        buttons = obs_data.buttons
        mount = next((btn for btn in buttons if btn.text == '装备'), None)
        call = next((btn for btn in buttons if btn.text == '召唤'), None)
        if mount is not None:
            return GenerateHelper.get_button_action(mount)
        elif call is not None:
            return GenerateHelper.get_button_action(call)
        else:
            return GenerateHelper.get_close_action(obs_data)

    def process_pet_page(self, obs_data: ObsData) -> dict:
        call = next((btn for btn in obs_data.buttons if btn.text == '召唤'), None)
        if call is not None:
            return GenerateHelper.get_common_action(call)
        else:
            return GenerateHelper.get_close_action(obs_data)

    def process_skill_page(self, commons: List[DetectionResult]) -> dict:
        """
        处理技能配置页面
        """
        point_plan = next((c for c in commons if c.class_name == '加点方案'), None)
        if point_plan is not None:
            down = False
            click_apply = False
            count = 0
            while not down and count < 3:
                # 点击加点方案
                count += 1
                action = GenerateHelper.get_common_action(point_plan)
                ExecHelper.execute_action(self.device_id, action)
                # 重新获取ui数据。
                new_obs = self.data_process.get_obs_data()
                apply = next((b for b in new_obs.buttons if b.text == "应用"), None)
                checked = next((c for c in new_obs.commons if c.class_name == "勾选"), None)
                if apply is not None and checked is not None:
                    # 已勾选，点击 应用
                    click_apply = True
                    ExecHelper.execute_action(self.device_id, GenerateHelper.get_common_action(apply))
                elif apply is not None and checked is None:
                    # 未勾选，点击 勾选
                    bbox = (apply.bbox[0] - 250, apply.bbox[1] + 15, apply.bbox[2] - 410, apply.bbox[3] - 4)
                    ExecHelper.execute_click(self.device_id, bbox)
                if click_apply or count > 2:
                    action = GenerateHelper.get_close_action(new_obs)
                    ExecHelper.execute_action(self.device_id, action)
                    down = True
            obs = self.data_process.get_obs_data()
            return GenerateHelper.get_close_action(obs)
        return {}
