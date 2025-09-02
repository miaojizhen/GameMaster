from cfg import ActionConfig, OFFSET_MAPPING
from utils import GameLogger, ADBController
logger = GameLogger("ExecHelper")

class ExecHelper:
    """执行助手静态工具类"""
    @staticmethod
    def execute_action(device_id: str, action: dict):
        """执行动作"""
        config = ActionConfig()
        if not action:
            return
        action_type = action.get('action_type')
        if action_type == config.button_action:
            button = action.get('params')
            ADBController.click(device_id, button.bbox)
            logger.debug(f"点击按钮：{button.text}")
        elif action_type == config.common_action:
            common = action.get('params')
            class_name = common.class_name
            if class_name in config.click_offset:
                x, y = OFFSET_MAPPING.get(class_name)
                ADBController.click_offset(device_id, common.bbox, x, y)
            else:
                ADBController.click(device_id, common.bbox)
            logger.debug(f"点击通用按钮：{common.class_name}")
        elif action_type == config.skill_action:
            skill = action.get('params')
            ADBController.click(device_id, skill.bbox)
            logger.debug(f"点击技能：{skill.class_name}")
        elif action_type == config.move_action:
            dx, dy, duration = action.get('params')
            ADBController.joystick_control(device_id, dx, dy, duration)
            logger.debug(f"移动：dx={dx}, dy={dy}, duration={duration}")
        elif action_type == config.view_action:
            dx, dy, duration = action.get('params')
            ADBController.smart_adjust_view(device_id, dx, dy, duration)
            logger.debug(f"视角：dx={dx}, dy={dy}, duration={duration}")

    @staticmethod
    def execute_click(device_id, bbox):
        """
        执行多个动作
        """
        ADBController.click(device_id, bbox)