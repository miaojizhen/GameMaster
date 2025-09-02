from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from typing import NamedTuple


from cfg.skill import SkillData
from core.data.scene_data import SceneContext


@dataclass
class DetectionResult:
    """YOLO检测结果数据结构
    包含目标检测的完整信息
    """
    class_name: str  # 类别名称
    bbox: Tuple[int, int, int, int]  # 边界框坐标 [x1, y1, x2, y2]
    confidence: float  # 置信度
    category_id: int  # 类别ID
    text:str = ""

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'class_name': self.class_name,
            'bbox': list(self.bbox),
            'confidence': self.confidence,
            'category_id': self.category_id,
        }
@dataclass
class DetectSkill(DetectionResult):
    skill_data: SkillData=None
    is_ready: bool = True
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'class_name': self.class_name,
            'bbox': list(self.bbox),
            'confidence': self.confidence,
            'category_id': self.category_id,
            'skill_data': self.skill_data.to_dict(),
            'is_ready': self.is_ready
        }
@dataclass
class FixAction:
    """固定动作"""
    class_name: str = ""  # 默认空字符串（参考 FIX_ACTION_MAPPING）
    bbox: Tuple[int, int, int, int] = (0, 0, 0, 0)  # 默认无效边界框
    confidence: float = 0.0  # 默认置信度为0
    is_ready: bool = True  # 状态（就绪/冷却），默认就绪

@dataclass
class DetectData:
    """检测数据容器
    包含各种检测对象的列表
    walkable_directions: 8方向可行走状态（[N, NE, E, SE, S, SW, W, NW]）
    """
    skills: List[DetectSkill] = field(default_factory=list)
    fixActions: List[FixAction] = field(default_factory=list)
    commons: List[DetectionResult] = field(default_factory=list)
    buttons: List[DetectionResult] = field(default_factory=list)
    walkable_directions: List[int] = field(default_factory=lambda: [0] * 8)
    monster_count: int = 0

@dataclass
class OCRResult:
    """OCR识别结果数据结构
    包含文本信息和位置坐标
    """
    text: str
    confidence: float
    bbox: Optional[List] = None  # 边界框坐标 [x1, y1, x2, y2]
    region: Optional[str] = None  # 文本所在区域


class NumericState(NamedTuple):
    """数值状态表示，包含原始值和归一化值"""
    current: str  # 当前值/总数
    normalized: float  # 归一化值 [0-1]，当前值除以总数

    @staticmethod
    def from_ratio_string(ratio_str: str, default_value: float = 0.0) -> 'NumericState':
        """将'x/y'格式的字符串转换为NumericState实例
        
        Args:
            ratio_str: 形如'400/600'的字符串或可转换为字符串的对象
            default_value: 默认值（当解析失败时使用）
        
        Returns:
            NumericState实例
        """
        try:
            # 强制类型转换处理
            if not isinstance(ratio_str, str):
                ratio_str = str(ratio_str)
                
            # 处理可能的空白字符
            ratio_str = ratio_str.strip()
            if not ratio_str:
                return NumericState(ratio_str, default_value)

            # 分割字符串
            parts = ratio_str.split('/')
            if len(parts) != 2:
                return NumericState(ratio_str, default_value)

            # 转换数值
            current = float(parts[0])
            max_value = float(parts[1])

            # 计算归一化值（处理除零异常）
            normalized = current / max_value if max_value != 0 else default_value

            return NumericState(ratio_str, normalized)
        except (ValueError, TypeError):
            return NumericState(ratio_str, default_value)

@dataclass
class OCRData:
    """OCR数据容器
    包含多个OCR识别结果
    """
    level: str = ""
    hp: NumericState = NumericState('0/1', 0.0)  # 生命值
    mp: NumericState = NumericState('0/1', 0.0)  # 魔法值
    fp: NumericState = NumericState('0/1', 0.0)  # 体力值
    hint: str = ""

@dataclass
class ObsData:
    """观测数据结构化定义
    包含语义信息和结构化数据
    
    新增特性：
    - 更精确的类型提示
    - 独立的特征分类
    - 改进的序列化方法
    """
    # 场景上下文
    scene_context: SceneContext = field(default_factory=SceneContext)
    # 检测数据
    skills: List[DetectSkill] = field(default_factory=list)
    fixActions: List[FixAction] = field(default_factory=list)
    commons: List[DetectionResult] = field(default_factory=list)
    buttons: List[DetectionResult] = field(default_factory=list)
    walkable_directions: List[int] = field(default_factory=lambda: [0] * 8)
    monster_count: int = 0
    # OCR数据
    level: str = ""
    hp: NumericState = NumericState('0/1', 0.0)  # 生命值
    mp: NumericState = NumericState('0/1', 0.0)  # 魔法值
    fp: NumericState = NumericState('0/1', 0.0)  # 体力值
    hint: str = ""

