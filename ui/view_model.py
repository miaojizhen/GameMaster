from typing import List, Dict
import os
import time
import cv2
import numpy as np
from PyQt6.QtCore import QObject, pyqtSignal
from utils.adb_controller import ADBController
from utils.logger import GameLogger
from utils.event_bus import EventBus, WORKING_STATE_CHANGED, FRAME_UPDATE, LOG_UPDATE
from core.worker import Worker
from train.auto_labeling import AutoLabelingTool


class ViewModel(QObject):
    working_state_changed = pyqtSignal(str, bool)  # 设备ID, 是否工作中
    frame_updated = pyqtSignal(str, np.ndarray)  # 设ID, 屏幕截图
    log_updated = pyqtSignal(str, str)  # 设备ID, 日志内容
    device_list_changed = pyqtSignal(object) #设备列表更新

    def __init__(self):
        super().__init__()
        self.logger = GameLogger("view_model")
        self.event_bus = EventBus()
        # 订阅全局事件
        self.event_bus.subscribe(WORKING_STATE_CHANGED, self._on_working_state_changed)
        self.event_bus.subscribe(FRAME_UPDATE, self._update_screen_display)
        self.event_bus.subscribe(LOG_UPDATE, self._update_global_log_display)
        self.devices = []
        self.device_states = {}  # 存储每个设备的状态
        self.device_workers: Dict[str, Worker] = {}  # 每个设备的工作线程

        # 初始化设备状态
        self.refresh_devices()

    def refresh_devices(self):
        """刷新设备列表，保持现有设备状态不变"""
        try:
            new_devices = ADBController.get_connected_devices()
            new_device_ids = {device['id'] for device in new_devices}
            existing_device_ids = {device['id'] for device in self.devices}

            # 添加新设备
            for device in new_devices:
                if device['id'] not in existing_device_ids:
                    self.devices.append(device)
                    self.device_states[device['id']] = {
                        'is_working': False,
                        'logs': []
                    }

            # 移除已断开连接的设备
            self.devices = [device for device in self.devices if device['id'] in new_device_ids]

            self.device_list_changed.emit(self.devices)
            self.logger.info(f"已刷新设备列表，找到 {len(self.devices)} 个设备")
        except Exception as e:
            self.logger.error(f"刷新设备列表失败: {str(e)}")

    def start_work(self, device_id: str):
        """开始工作"""
        try:
            # 启动对应设备的Worker
            if device_id not in self.device_workers:
                self.device_workers[device_id] = Worker(device_id)
            self.device_workers[device_id].start()
            self.device_states[device_id]['is_working'] = True
            self.working_state_changed.emit(device_id, True)
            self.logger.info(f"启动设备 {device_id}")
            #启动游戏
            ADBController.start_dragon_nest(device_id)

        except Exception as e:
            self.logger.error(f"启动设备 {device_id} 失败: {str(e)}")

    def _on_working_state_changed(self, device_id, is_working):
        self.working_state_changed.emit(device_id, is_working)

    def _update_screen_display(self, device_id, frame):
        self.frame_updated.emit(device_id, frame)

    def _update_global_log_display(self, module_name, message):
        self.log_updated.emit(module_name, message)

    def stop_work(self, device_id: str):
        """停止工作"""
        try:
            # 停止对应设备的Worker
            if device_id in self.device_workers:
                self.device_workers[device_id].stop()
                self.device_states[device_id]['is_working'] = False
                self.working_state_changed.emit(device_id, False)
                self.logger.info(f"停止设备 {device_id}")
            else:
                self.logger.error(f"设备 {device_id} 未找到对应的Worker")
        except Exception as e:
            self.logger.error(f"停止设备 {device_id} 失败: {str(e)}")
            

    def take_screenshot(self, device_id: str) -> bool:
        """截图并保存"""
        try:
            # 确保截图目录存在
            screenshot_dir = "/Users/strike/Game/GameMaster/train/data/input"
            os.makedirs(screenshot_dir, exist_ok=True)
            
            # 获取当前帧
            frame = self.device_workers[device_id].data_processor.get_frame()
            if frame is not None:
                # 生成文件名
                timestamp = int(time.time())
                filename = f"screenshot_{device_id}_{timestamp}.png"
                filepath = os.path.join(screenshot_dir, filename)
                
                # 保存截图
                cv2.imwrite(filepath, frame)
                self.logger.info(f"截图已保存: {filepath}")
                return True
            else:
                self.logger.warning(f"无法获取设备 {device_id} 的画面")
                return False
        except Exception as e:
            self.logger.error(f"截图失败: {str(e)}")
            return False

    def auto_label(self, device_id: str) -> bool:
        """自动标注截图"""
        try:
            # 创建自动标注工具实例
            auto_labeler = AutoLabelingTool(
                model_path="/Users/strike/Game/StrikeGame/models/yolo/best.pt",
                confidence_threshold=0.5
            )
            
            # 执行自动标注
            input_dir = "/Users/strike/Game/GameMaster/train/data/input"
            output_dir = "/Users/strike/Game/GameMaster/train/data/output"
            
            auto_labeler.auto_label_directory(
                input_dir=input_dir,
                output_base_dir=output_dir,
                save_images=True,
                image_extensions=['.jpg', '.png']
            )
            
            self.logger.info(f"设备 {device_id} 的自动标注完成")
            return True
        except Exception as e:
            self.logger.error(f"自动标注失败: {str(e)}")
            return False