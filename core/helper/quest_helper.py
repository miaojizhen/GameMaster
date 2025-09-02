import random
import time

from cfg import ActionConfig
from core.data.data_process import DataProcess
from core.decision.prioritize import Prioritize
from core.helper.generate_helper import GenerateHelper
from utils import GameLogger, extract_numeric_distance


class QuestHelper:
    """任务助手"""

    def __init__(self, device_id: str, data_processor: DataProcess):
        self.device_id = device_id
        self.logger = GameLogger("QuestHelper")
        self.data_processor = data_processor
        self.last_distance = 0
        self.config = ActionConfig()
        self.click_commons = self.config.click_commons
        self.count = 0

    def start_quest(self) -> dict:
        """启动任务处理，返回应该执行的动作"""
        # 获取当前观测数据
        obs = self.data_processor.get_obs_data()
        # 检查是否需要停止（优先处理其他元素）
        action = Prioritize.prioritize(obs)
        if action:
            return action
            
        # 查找并点击任务导航
        quest_nav = next((c for c in obs.commons if c.class_name == '任务导航'), None)
        if quest_nav:
            current_distance = extract_numeric_distance(getattr(quest_nav, 'text', '0'))
            distance_change = abs(current_distance - self.last_distance)

            if distance_change < 10:
                self.count += 1
                if self.count > 8:  # 减少连续计数阈值，提高响应速度
                    self.count = 0
                    # 返回空动作，表示任务导航完成
                    return {}
            else:
                # 距离变化明显，重置计数
                self.count = 0
                self.last_distance = current_distance
                # 随机休眠
                time.sleep(random.uniform(0.5, 1.5))
                return GenerateHelper.get_common_action(quest_nav)
        return {}