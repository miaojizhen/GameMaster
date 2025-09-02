import threading

from core.data.data_process import DataProcess
from core.decision.base_decision import BaseDecision
from core.helper.exec_helper import ExecHelper
from utils.logger import GameLogger
from utils.event_bus import EventBus, WORKING_STATE_CHANGED


class Worker:
    def __init__(self, device_id: str):
        self.device_id = device_id
        self.logger = GameLogger(f"Worker-{device_id}")
        self.is_running = False
        self.thread = None
        self.data_processor = DataProcess(self.device_id)
        # 创建决策器实例
        self.decision = BaseDecision(device_id,self.data_processor)
        # 获取事件总线实例
        self.event_bus = EventBus()

    def start(self):
        """启动工作线程"""
        if self.is_running:
            self.logger.warning(f"设备 {self.device_id} 已在运行中")
            return

        self.is_running = True
        # 通过事件总线通知状态变更
        self.event_bus.trigger(WORKING_STATE_CHANGED, self.device_id, True)
            
        self.thread = threading.Thread(target=self._work_loop, daemon=True, name=f"Worker-{self.device_id}")
        self.thread.start()
        self.logger.info(f"设备 {self.device_id} 工作线程已启动")

    def stop(self):
        """停止工作线程"""
        if not self.is_running:
            self.logger.warning(f"设备 {self.device_id} 未在运行中")
            return
        self.is_running = False
        
        # 通过事件总线通知状态变更
        self.event_bus.trigger(WORKING_STATE_CHANGED, self.device_id, False)
            
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=5)  # 等待最多5秒
        self.logger.info(f"设备 {self.device_id} 工作线程已停止")

    def _work_loop(self):
        """工作循环"""
        # 延迟导入以避免循环依赖
        while self.is_running:
            try:
                # 获取观测数据
                obs_data = self.data_processor.get_obs_data()
                # 基于观测数据做出决策
                action = self.decision.make_decision(obs_data)
                # 执行动作
                ExecHelper.execute_action(self.device_id,action)
            except Exception as e:
                self.logger.error(f"设备 {self.device_id} 工作过程中出错: {str(e)}")
        self.logger.info(f"设备 {self.device_id} 工作循环已结束")
