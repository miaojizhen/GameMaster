from typing import List, Dict, Union
import cv2
import numpy as np
import easyocr

from cfg import OCRConfig
from core.data.obs_data import OCRResult, NumericState, OCRData
from utils.logger import GameLogger
from utils.exception_handler import exception_handler

class OCRProcessor:
    _instance = None
    _initialized = False
    _config = OCRConfig()

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self._reader = None
            self._text_cache = {}
            self.logger = GameLogger("OCRProcessor")
            self._initialized = True

    def initialize(self):
        """初始化OCR模型（延迟加载）"""
        if self._reader is None:
            self._reader = easyocr.Reader(
                self._config.languages,
                download_enabled=self._config.download_enabled,
                model_storage_directory=self._config.model_path,
                gpu=self._config.gpu
            )
            self._warmup_model()

    def _warmup_model(self):
        """模型预热"""
        dummy_frame = np.zeros((100, 100, 3), dtype=np.uint8)
        self._reader.readtext(dummy_frame)

    def read_text(self, frame: np.ndarray, region: str = None) -> List[OCRResult]:
        """通用文本识别方法"""
        try:
            self.initialize()

            # 检查输入帧是否为空
            if frame is None or frame.size == 0:
                self.logger.warning(f"输入帧为空，区域: {region}")
                return []

            # 缓存检查
            frame_hash = hash(frame.tobytes())
            cache_key = f"{frame_hash}_{region}" if region else str(frame_hash)
            if cache_key in self._text_cache:
                return self._text_cache[cache_key]

            # 预处理
            gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            # 推理
            results = self._reader.readtext(
                gray_frame,
                decoder='greedy',
                text_threshold=self._config.recognition_threshold,
                width_ths=self._config.width_ths,
                height_ths=self._config.height_ths
            )

            # 后处理
            processed = [
                OCRResult(
                    text=res[1],
                    confidence=res[2],
                    bbox=res[0],
                    region=region
                ) for res in results
            ]

            # 更新缓存
            self._text_cache[cache_key] = processed
            return processed

        except Exception as e:
            self.logger.error(f"OCR处理失败: {str(e)}")
            return []

    @exception_handler()
    def get_character_info(self, frame: np.ndarray) -> Dict[str, Union[str, Dict]]:
        """优化后的角色信息识别"""
        try:
            # 定义检测区域配置
            regions = {
                'level': (114, 16, 29, 29),
                'hp': (60, 165, 22, 300),
                'mp': (90, 155, 22, 300),
                'fp': (115, 145, 22, 300)
            }

            results = {}
            for key, (y, x, h, w) in regions.items():
                region = frame[y:y + h, x:x + w]
                ocr_results = self.read_text(region, key)

                if key == 'level':
                    results[key] = self._parse_single_value(ocr_results)
                else:
                    results[key] = self._parse_slash_value(ocr_results)

            return results

        except Exception as e:
            self.logger.error(f"角色信息识别失败: {str(e)}")
            return {
                'level': '0',
                'hp': '0/0',
                'mp': '0/0',
                'fp': '0/0'
            }

    def _parse_single_value(self, results: List[OCRResult]) -> str:
        """解析单个数值"""
        return results[0].text if results else '0'

    def _parse_slash_value(self, results: List[OCRResult]) -> str:
        """解析带斜杠的数值"""
        if not results:
            return '0/0'
        text = results[0].text
        return text if '/' in text else '0/0'

    def get_game_info(self, frame: np.ndarray) ->OCRData:
        """获取完整游戏信息"""
        ocr_data = OCRData()
        character_info = self.get_character_info(frame)
        ocr_data.level  = character_info['level']
        ocr_data.hp = NumericState.from_ratio_string(character_info['hp'])
        ocr_data.mp = NumericState.from_ratio_string(character_info['mp'])
        ocr_data.fp = NumericState.from_ratio_string(character_info['fp'])
        ocr_data.map = self._get_map_name(frame)
        ocr_data.hint = self._get_tutorial_hint(frame)
        return ocr_data

    def _get_map_name(self, frame: np.ndarray) -> str:
        """优化后的地图名称识别"""
        try:
            region = frame[7:63, 1620:1832]  # y1:y2, x1:x2
            results = self.read_text(region, 'map')
            return results[0].text if results else ''
        except Exception as e:
            self.logger.error(f"地图名称识别失败: {str(e)}")
            return ''

    def _get_tutorial_hint(self, frame: np.ndarray) -> str:
        """优化后的引导提示识别"""
        try:
            region = frame[150:320, 720:1220]
            results = self.read_text(region, 'tutorial')
            if not results:
                return ''
            return ''.join(r.text.strip() for r in results).replace(' ', '')
        except Exception as e:
            self.logger.error(f"引导提示识别失败: {str(e)}")
            return ''

    def find_text_in_frame(self, frame: np.ndarray, target_text: str) -> List[OCRResult]:
        """全屏寻找指定字符串
        
        Args:
            frame: 输入图像帧 (np.ndarray)
            target_text: 要寻找的目标字符串
            
        Returns:
            List[OCRResult]: 所有匹配目标字符串的OCR结果列表
        """
        try:
            # 检查输入帧是否为空
            if frame is None or frame.size == 0:
                self.logger.warning("输入帧为空")
                return []
                
            # 检查目标字符串是否为空
            if not target_text or not target_text.strip():
                self.logger.warning("目标字符串为空")
                return []
                
            # 获取全屏OCR结果
            all_ocr_results = self.read_text(frame, 'full_screen')
            
            # 过滤匹配目标字符串的结果
            matched_results = []
            target_text_clean = target_text.strip()
            
            for ocr_result in all_ocr_results:
                # 清理OCR识别的文本
                ocr_text_clean = ocr_result.text.strip()
                
                # 检查是否包含目标字符串（支持部分匹配）
                if target_text_clean in ocr_text_clean:
                    matched_results.append(ocr_result)
                    
            self.logger.info(f"在帧中找到 {len(matched_results)} 个匹配 '{target_text}' 的结果")
            return matched_results
            
        except Exception as e:
            self.logger.error(f"全屏寻找字符串失败: {str(e)}")
            return []