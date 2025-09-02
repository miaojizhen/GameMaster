from typing import Any, Optional

from cfg import ActionConfig
from core.data.obs_data import DetectionResult, ObsData
from core.helper.generate_helper import GenerateHelper
from utils import GameLogger

logger = GameLogger("Prioritize")

class Prioritize:

    @staticmethod
    def prioritize(obs: ObsData) -> dict[str, Any] | None:
        """
        统一优先处理逻辑
        按照优先级顺序处理：弹窗 > 公告 > 对话 > 其他通用元素 > 按钮
        """
        commons = obs.commons
        buttons = obs.buttons
        
        if not commons and not buttons:
            return None
            
        # 1. 优先处理pop_common弹窗 ['引导左', '引导右', '引导上', '引导下', '跳过']
        pop_common = Prioritize._handle_pop_common(commons)
        if pop_common:
            return pop_common

        # 2. 优先关闭公告类弹窗
        announcement = Prioritize._handle_announcement(commons)
        if announcement:
            return announcement

        # 3. 按click_commons顺序处理其他通用元素
        common_action = Prioritize._handle_common_elements(commons)
        if common_action:
            return common_action

        # 4. 处理对话框（按优先级排序）
        dialog = Prioritize._handle_dialogs(commons)
        if dialog:
            return dialog
            
        # 5. 按click_buttons顺序处理按钮
        button_action = Prioritize._handle_buttons(buttons)
        if button_action:
            return button_action
            
        return None

    @staticmethod
    def _handle_pop_common(commons: list[DetectionResult]) -> Optional[dict]:
        """处理弹窗元素"""
        common = next((c for c in commons if c.class_name in ActionConfig.pop_common), None)
        if common:
            return GenerateHelper.get_common_action(common)
        return None

    @staticmethod
    def _handle_announcement(commons: list[DetectionResult]) -> Optional[dict]:
        """处理公告类弹窗"""
        close_button = next((c for c in commons if c.class_name == '关闭按钮'), None)
        if close_button is not None and (
                len(commons) == 1 or close_button.text in ['公告', '药水装配', '15级可解锁转职']):
            return GenerateHelper.get_common_action(close_button)
        return None

    @staticmethod
    def _handle_dialogs(commons: list[DetectionResult]) -> Optional[dict]:
        """处理对话框元素"""
        dialogs = [c for c in commons if c.class_name == '对话']
        if not dialogs:
            return None
            
        # 过滤掉左下角的“对话”控件（bbox 的 x 小于 100 且 y 大于 900）
        filtered_dialogs = [
            dialog for dialog in dialogs 
            if not (dialog.bbox[0] < 100 and dialog.bbox[1] > 900)
        ]

        # 如果有多个对话框，按优先级排序
        if len(filtered_dialogs) > 1:
            config = ActionConfig()
            # 按text属性排序（优先级高的排在前面）
            sorted_dialogs = sorted(
                filtered_dialogs,
                key=lambda x: (
                    getattr(x, 'text', '') not in config.chat_order,
                    config.chat_order.index(getattr(x, 'text', '')) if getattr(x, 'text', '') in config.chat_order else len(config.chat_order)
                )
            )
            if sorted_dialogs:
                logger.info(f"优先处理确定对话框：{sorted_dialogs[0].class_name}({getattr(sorted_dialogs[0], 'text', '')})")
                return GenerateHelper.get_common_action(sorted_dialogs[0])
        elif filtered_dialogs:  # 只有一个对话框直接处理
            dialog = filtered_dialogs[0]
            if dialog.text != '对话' and dialog.text != '':
                logger.info(f"优先处理确定对话框：{dialog.class_name}({getattr(dialog, 'text', '')})")
                return GenerateHelper.get_common_action(dialog)
        return None

    @staticmethod
    def _handle_common_elements(commons: list[DetectionResult]) -> Optional[dict]:
        """处理其他通用元素"""
        config = ActionConfig()
        for target_class in config.click_commons:
            # 查找当前class_name的元素（排除对话元素，因为已经单独处理过了）
            matched_commons = [c for c in commons if c.class_name == target_class and c.class_name != '对话']
            if not matched_commons:
                continue
            # 返回第一个匹配项
            return GenerateHelper.get_common_action(matched_commons[0])
            
        return None

    @staticmethod
    def _handle_buttons(buttons: list[DetectionResult]) -> Optional[dict]:
        """处理按钮元素"""
        if not buttons:
            return None
            
        # 优先处理弹窗按钮 ['进入', '确定', '使用', '是', '确认']
        config = ActionConfig()
        button = next((b for b in buttons if b.text in config.click_buttons), None)
        if button is not None:
            logger.info(f"优先处理button：{button.text}")
            return GenerateHelper.get_button_action(button)
            
        return None