from typing import Dict, Any  # 添加完整类型注解

import numpy as np
import torch

from cfg.action import ActionConfig
from cfg.yolo import LOGIN_FLAGS, TUTORIAL_HINT, DUNGEON_FLAGS
from core.data.obs_data import ObsData, DetectData, OCRData
from core.data.scene_data import SCENE_TYPES, SceneContext
from core.data.tutorial_data import TutorialManager
from core.detect.ocr_processor import OCRProcessor
from core.detect.screen_capture import ScreenCapture
from core.detect.vision_detect import VisionDetector
from utils.event_bus import EventBus, FRAME_UPDATE
from utils.logger import GameLogger


class DataProcess:
    """数据处理类，负责将原始观测数据转换为网络可用格式"""

    def __init__(self,device_id:str):
        self.logger = GameLogger('DataProcess')
        # 初始化视觉检测模块
        self.device_id = device_id
        self.capture = ScreenCapture(device_id)
        self.ocr_processor = OCRProcessor()
        self.vision_detector = VisionDetector()
        self.device = torch.device(
            "cuda" if torch.cuda.is_available() else
            "mps" if torch.backends.mps.is_available() else
            "cpu"
        )
        self.event_bus = EventBus()  # 使用全局EventBus实例
        self.action_config = ActionConfig()

    def get_frame(self) -> np.ndarray:
        return self.capture.get_screenshot()

    # 从frame中获取观测原始数据
    def get_obs_data(self) -> ObsData:
        frame = self.capture.get_screenshot()
        obs_data = ObsData()
        # 更新数据
        detect_data,annotation_frame = self.vision_detector.detect(frame)
        if annotation_frame is not None:
            # 传递设备ID和注释帧到UI
            self.event_bus.trigger(FRAME_UPDATE, self.device_id, annotation_frame)
        #检测数据
        obs_data.skills = detect_data.skills
        obs_data.fixActions = detect_data.fixActions
        obs_data.commons = detect_data.commons
        obs_data.buttons = detect_data.buttons
        obs_data.walkable_directions = detect_data.walkable_directions
        obs_data.monster_count = self.get_monster_count(detect_data)
        #OCR数据
        ocr_data = self.ocr_processor.get_game_info(frame)
        obs_data.level = ocr_data.level
        obs_data.hp = ocr_data.hp
        obs_data.mp = ocr_data.mp
        obs_data.fp = ocr_data.fp
        obs_data.hint = ocr_data.hint
        #场景数据
        scene_context = self.update_scene(detect_data, ocr_data)
        obs_data.scene_context = scene_context
        return obs_data

    def get_monster_count(self, detect_data: DetectData) -> int:
        # 统计commons中'目标','怪物','地图怪物'的数量
        monster_classes = ['目标', '怪物', '地图怪物']
        common_count = sum(1 for c in detect_data.commons 
                          if getattr(c, 'class_name', None) in monster_classes)
        
        # 获取monster_count值，处理None情况
        monster_count = getattr(detect_data, 'monster_count', 0)
        
        # 返回两者中的最大值
        self.logger.info(f"common_count: {common_count}, map_count: {monster_count}")
        return max(common_count, monster_count)

    def update_scene(self, detect_data: DetectData, ocr_data: OCRData) -> SceneContext:
        """处理场景特征
        Args:
        Returns:
            Dict[str, Any]: 场景特征字典
        """
        # 初始化候选场景列表
        candidates = []
        # 1. 登录场景候选
        commons = detect_data.commons
        for common in commons:
            if common.class_name in LOGIN_FLAGS and common.confidence > 0.6:
                scene_context = SceneContext(scene_type=SCENE_TYPES.get('login', 0), confidence=common.confidence,metadata={
                    'flag': common.class_name
                })
                candidates.append(scene_context)
                break  # 登录场景匹配后无需继续
        for button in detect_data.buttons:
            if button.text == '登录' and button.confidence > 0.6:
                scene_context = SceneContext(scene_type=SCENE_TYPES.get('login', 0), confidence=button.confidence,metadata={
                    'flag': '登录按钮'
                })
                candidates.append(scene_context)
                break
        # 2. 新手教学场景候选
        hint = ocr_data.hint
        level = ocr_data.level
        if any(flag in hint for flag in TUTORIAL_HINT):
            confidence = 0.9 if level == '1' else 0.8
            scene_context = SceneContext(SCENE_TYPES.get('tutorial', 0), confidence, {
                'hint': hint,
                'level': level,
                'tutorial_step': TutorialManager.find_tutorial_step(hint)
            })
            candidates.append(scene_context)

        # 3. 副本场景候选
        dungeon_count = sum(1 for common in commons
                            if common.class_name in DUNGEON_FLAGS and common.confidence > 0.6)
        if dungeon_count > 0:
            confidence = 0.9 if dungeon_count >= 2 else 0.8
            scene_context = SceneContext(SCENE_TYPES.get('dungeon', 0), confidence, {
                'flag': '双副本标志'} if dungeon_count >= 2 else {'flag': '副本标志'
            })
            candidates.append(scene_context)

        # 4. 默认场景（空闲）
        if not candidates:
            scene_context = SceneContext(SCENE_TYPES.get('default', 0), 0.5,{})
            candidates.append(scene_context)

        # 按置信度排序，选择最高置信度的场景
        candidates.sort(key=lambda x: x.confidence, reverse=True)
        best_candidate = candidates[0]
        
        # 检查场景切换的稳定性，防止因YOLO检测遗漏导致的误判
        if hasattr(self, '_last_scene_context'):
            last_scene = self._last_scene_context
            current_scene = best_candidate
            
            # 如果从副本场景突然变为其他场景，需要更高的置信度才允许切换
            if (last_scene.scene_type == SCENE_TYPES.get('dungeon', 3) and 
                current_scene.scene_type != SCENE_TYPES.get('dungeon', 3) and 
                current_scene.confidence < 0.8):
                # 保持副本场景，除非有足够高的置信度证明场景确实切换了
                self.logger.debug(f"防止误判场景切换: 保持副本场景，当前置信度 {current_scene.confidence} < 0.8")
                best_candidate = last_scene
            # 如果从其他场景切换到副本场景，也需要足够的置信度
            elif (last_scene.scene_type != SCENE_TYPES.get('dungeon', 3) and 
                  current_scene.scene_type == SCENE_TYPES.get('dungeon', 3) and 
                  current_scene.confidence < 0.7):
                # 保持原场景，除非有足够高的置信度证明进入了副本场景
                self.logger.debug(f"防止误判场景切换: 保持原场景，副本场景置信度 {current_scene.confidence} < 0.7")
                best_candidate = last_scene
        
        # 保存当前场景作为下次比较的依据
        self._last_scene_context = best_candidate
        return best_candidate
