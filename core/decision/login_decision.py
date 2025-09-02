from typing import Dict, Any

from core.data.obs_data import ObsData
from core.helper.generate_helper import GenerateHelper
from utils import GameLogger


class LoginDecision:
    def __init__(self, device_id: str):
        self.logger = GameLogger(f"LoginDecision-{device_id}")

    def make_login_decision(self, obs_data: ObsData) -> Dict[str, Any]:
        commons = obs_data.commons
        buttons = obs_data.buttons
        # 获取进入游戏和登录按钮控件
        login_common = next((c for c in commons if c.class_name == '登录按钮'), None)
        login_button = next((b for b in buttons if b.text == '登录'), None)
        if login_common is not None:
            self.logger.debug(f"登录场景：{login_common.class_name}")
            return GenerateHelper.get_common_action(login_common)
        elif login_button is not None:
            self.logger.debug(f"登录场景：{login_button.text}")
            return GenerateHelper.get_button_action(login_button)
        else:
            enter_game = next((c for c in commons if c.class_name == '进入游戏'), None)
            self.logger.debug(f"登录场景：{enter_game.class_name}")
            # select_role = next((c for c in commons if c.class_name == '角色_选中'), None) 后续添加
            return GenerateHelper.get_common_action(enter_game)
