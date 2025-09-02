from dataclasses import dataclass, field
from typing import List


@dataclass
class OCRConfig:
    """OCR配置"""
    model_path: str = "/Users/strike/.EasyOCR/model/"
    languages: List[str] = field(default_factory=lambda: ['ch_sim', 'en'])
    gpu: bool = True
    recognition_threshold: float = 0.5
    download_enabled: bool = False
    merge_text_lines: bool = True
    width_ths: float = 0.5
    height_ths: float = 0.5