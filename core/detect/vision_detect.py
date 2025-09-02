import cv2
import numpy as np
import torch
from ultralytics import YOLO
from typing import List, Tuple

from cfg import YOLOConfig
from cfg.skill import FIX_ACTIONS, SKILL_ACTIONS, SKILLS_CONFIG
from core.data.obs_data import DetectData, DetectionResult, DetectSkill, FixAction
from utils.logger import GameLogger
from core.detect.minimap_processor import MinmapProcessor  # 局部导入避免循环依赖
from core.detect.ocr_processor import OCRProcessor  # 局部导入避免循环依赖

class VisionDetector:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self._yolo_model = None
            self._ocr_processor = None
            self.logger = GameLogger("VisionDetector")
            self.color_map = {
                'skills': (0, 255, 0),  # 绿色 - 技能
                'buttons': (255, 0, 0),  # 红色 - 按钮
                'map_data': (255, 255, 0),
                'commons': (0, 0, 255)  # 蓝色 - 普通元素
            }
            self.minmap_processor = MinmapProcessor()
            self._initialized = True
            self.config = YOLOConfig()

    def initialize(self):
        """初始化模型（延迟加载）"""
        if self._yolo_model is None:
            model_path = self.config.model_path
            self._yolo_model = YOLO(model_path)

            if torch.cuda.is_available():
                self._yolo_model.to("cuda")
            elif torch.backends.mps.is_available():
                self._yolo_model.to("mps")
            else:
                self._yolo_model.to("cpu")
            self._yolo_model.fuse()
            self.logger.info(f"YOLO模型已加载，设备: {self._yolo_model.device}")

        if self._ocr_processor is None:

            self._ocr_processor = OCRProcessor()

    def detect(self, frame: np.ndarray) -> Tuple[DetectData, np.ndarray]:
        try:
            self.initialize()
            # 推理
            with torch.no_grad():
                results = self._yolo_model(
                    frame,
                    half=self.config.use_fp16,
                    conf=self.config.confidence_threshold,
                    verbose=False
                )
            # 后处理
            detect_data = self._process_results(results[0], frame)
            # 处理小地图可行走区域
            detect_data.walkable_directions = self.minmap_processor.detect_walkable_area(frame)
            detect_data.monster_count = self.minmap_processor.detect_monster(frame)
            return detect_data,frame

        except Exception as e:
            self.logger.error(f"检测失败: {str(e)}")
            return DetectData(),frame

    def _process_results(self, result, original_frame) -> DetectData:
        """处理YOLO检测结果"""
        detect_data = DetectData()
        # 定义不同类别的绘制颜色
        if not result.boxes:
            return detect_data
            
        # 置信度阈值
        confidence_threshold = 0.72
        
        for box in result.boxes:
            # 基础信息提取
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            conf = box.conf.item()
            class_id = int(box.cls.item())
            class_name = result.names[class_id]
            
            # 过滤置信度低于阈值的检测结果
            if conf < confidence_threshold:
                continue
                
            # 过滤非目标类别
            if class_name not in self.config.class_names:
                continue
            # 创建检测结果对象
            det_result = DetectionResult(
                class_name=class_name,
                bbox=(x1, y1, x2, y2),
                confidence=conf,
                category_id=class_id,
            )
            # 分类处理
            if class_name =='按钮':
                det_result.text = self._get_button_text(original_frame, det_result.bbox)
                detect_data.buttons.append(det_result)
                color = self.color_map['buttons']
            elif class_name in ['任务导航']:
                det_result.text = self._get_button_text(original_frame, det_result.bbox)
                detect_data.commons.append(det_result)
                color = self.color_map['commons']
            elif class_name == '对话':
                det_result.text = self._get_page_text(original_frame, det_result.bbox)
                detect_data.commons.append(det_result)
                color = self.color_map['commons']
            elif class_name in SKILL_ACTIONS:
                det_result = DetectSkill(
                    class_name=class_name,
                    bbox=(x1, y1, x2, y2),
                    confidence=conf,
                    category_id=class_id,
                )
                det_result.is_ready = '冷却' not in class_name
                # 从SKILLS_CONFIG获取对应技能数据
                skill_type = class_name.split('_')[0]
                if skill_type in SKILLS_CONFIG:
                    det_result.skill_data = SKILLS_CONFIG[skill_type].data
                detect_data.skills.append(det_result)
                color = self.color_map['skills']
            elif class_name in FIX_ACTIONS:
                fix_action = FixAction()
                fix_action.is_ready = '冷却' not in class_name
                fix_action.class_name = class_name
                fix_action.confidence  = conf
                fix_action.bbox = (x1, y1, x2, y2)
                detect_data.fixActions.append(fix_action)
                color = self.color_map['skills']
            elif class_name == '关闭按钮':
                det_result.text = self._get_close_text(original_frame, det_result.bbox)
                detect_data.commons.append(det_result)
                color = self.color_map['commons']
            else:
                if class_name == '页面标签':
                    det_result.text = self._get_page_text(original_frame, det_result.bbox)
                detect_data.commons.append(det_result)
                color = self.color_map['commons']
            # 绘制矩形框
            cv2.rectangle(original_frame, (x1, y1), (x2, y2), color, 2)
        return detect_data

    def _get_button_text(self,frame: np.ndarray, bbox: Tuple[int, int, int, int]) -> str:
        """使用OCRProcessor识别按钮文本"""
        try:
            x1, y1, x2, y2 = bbox
            button_region = frame[y1:y2, x1:x2]
            results = self._ocr_processor.read_text(button_region, 'button')
            return results[0].text if results else ""
        except Exception as e:
            self.logger.error(f"按钮文本识别失败: {str(e)}")
            return ""
    def _get_page_text(self,frame: np.ndarray, bbox: Tuple[int, int, int, int]) -> str:
        """使用OCRProcessor识别页面文本"""
        try:
            x1, y1, x2, y2 = bbox
            # 扩展右侧区域以获取完整文本
            y1 = max(10,y1-30)
            expanded_region = frame[y1:y2+30, x2:x2 + 300]  # 向右扩展300像素
            results = self._ocr_processor.read_text(expanded_region, 'page')
            
            # 优先选择包含中文字符的结果
            return self._get_chinese_text(results)
        except Exception as e:
            self.logger.error(f"页面文本识别失败: {str(e)}")
            return ""

    def _get_close_text(self,frame: np.ndarray, bbox: Tuple[int, int, int, int]) -> str:
        """使用OCRProcessor识别关闭按钮文本"""
        try:
            x1, y1, x2, y2 = bbox
            y1 = max(10, y1 - 30)
            close_region = frame[y1:y2+30, 300:x1]
            results = self._ocr_processor.read_text(close_region, 'close')
            return self._get_chinese_text(results)
        except Exception as e:
            self.logger.error(f"关闭按钮文本识别失败: {str(e)}")
            return ""


    def _get_chinese_text(self,results)->str:
        # 优先选择包含中文字符的结果
        chinese_results = []
        other_results = []
        for result in results:
            # 检查文本中是否包含中文字符
            if any('\u4e00' <= char <= '\u9fff' for char in result.text):
                chinese_results.append(result)
            else:
                other_results.append(result)

        # 如果有包含中文的文本，优先返回置信度最高的中文结果
        # 否则返回置信度最高的其他结果
        if chinese_results:
            best_result = max(chinese_results, key=lambda r: r.confidence)
            return best_result.text
        elif other_results:
            best_result = max(other_results, key=lambda r: r.confidence)
            return best_result.text
        else:
            return ""

    def _get_number_text(self,results)->str:
        number_results = []
        for result in results:
            # 检查文本是否为数字
            if result.text.isdigit():
                number_results.append(result)
        if number_results:
            best_result = max(number_results, key=lambda r: r.confidence)
            return best_result.text
        else:
            # 如果没有直接的数字，尝试从文本中提取数字
            for result in results:
                # 使用正则表达式提取数字
                import re
                numbers = re.findall(r'\d+', result.text)
                if numbers:
                    # 如果找到数字，选择置信度最高的结果中的第一个数字
                    best_result = max([result], key=lambda r: r.confidence) if not number_results else max(number_results, key=lambda r: r.confidence)
                    return re.findall(r'\d+', best_result.text)[0] if re.findall(r'\d+', best_result.text) else ""
            return ""
