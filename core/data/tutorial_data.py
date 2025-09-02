import re
import logging
from enum import IntFlag
from dataclasses import dataclass
from typing import Dict, Any, List, Optional, Pattern
from cfg.action import ActionConfig as config
import sys
import os
# 确保项目根目录在Python路径中
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.append(project_root)
from utils.logger import GameLogger

# 初始化日志
logger = GameLogger(__name__)

@dataclass
class TutorialStep:
    """教学步骤数据模型

    Attributes:
        name: 步骤名称
        hint: 教学提示文本
        valid_action: 预期动作类型
        class_name: 动作参数
        success_criteria: 成功标准
    """
    name: str
    hint: str
    valid_action: str
    class_name: list[str]
    success_criteria: Dict[str, Any]
        
    def __eq__(self, other):
        if not isinstance(other, TutorialStep):
            return False
        return self.name == other.name

    def match_score(self, hit_text: str) -> float:
        """计算当前步骤与给定文本的匹配强度

        Args:
            hit_text: OCR识别的文本

        Returns:
            匹配强度分数（0-100）
        """
        if not hit_text or not self.hint:
            return 0
        # 完全匹配
        if self.hint in hit_text:
            return 100

        # 部分匹配（至少匹配hint的50%）
        partial_match = sum(1 for i in range(len(self.hint)-1)
                          if self.hint[i:i+2] in hit_text)

        return min(90, partial_match * 20)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'name': self.name,
            'hint': self.hint,
            'valid_action': self.valid_action,
            'class_name': self.class_name,
            'success_criteria': self.success_criteria
        }

class TutorialManager:
    """教学步骤管理器

    功能特性：
    - 统一教学步骤管理
    - 智能文本匹配
    - 动态配置更新
    """
    _STEPS: List[TutorialStep] = [
        # 闪避教学
        TutorialStep(
            name="闪避教学",
            hint="闪避按钮",
            valid_action='fixed_action',
            class_name=["闪避按钮"],
            success_criteria={
               'class_name': '完成',#commons中包含完成
                'hint': '攻击按键'#hint 提示信息中包含 攻击按键
            }
        ),
        # 攻击教学
        TutorialStep(
            name="攻击教学",
            hint="攻击按键",
            valid_action='fixed_action',
            class_name=["攻击"],
            success_criteria={
                'class_name': '完成',  # commons中包含完成
                'hint': '特殊攻击'  # hint 提示信息中包含
            }
        ),
        # 特殊技能教学
        TutorialStep(
            name="特殊技能教学",
            hint="特殊攻击",
            valid_action='fixed_action',
            class_name=["特殊攻击"],
            success_criteria={
                'class_name': '完成',  # commons中包含完成
                'hint': '技能'  # hint 提示信息中包含
            }
        ),
        # 技能释放教学
        TutorialStep(
            name="技能释放教学",
            hint="技能",
            valid_action='skill_action',
            class_name=['输出_就绪','爆发_就绪','突进_就绪','攻击'],
            success_criteria={
                'class_name': '完成',  # commons中包含完成
                'hint': '对话'  # hint 提示信息中包含
            }
        ),
        # 对话教学
        TutorialStep(
            name="对话教学",
            hint="对话",
            valid_action='find_action',
            class_name=['NPC','对话'],
            success_criteria={
               'class_name':'NPC'  # commons中包含完成
            }
        ),
        # 宝箱教学
        TutorialStep(
            name="宝箱教学",
            hint="宝箱",
            valid_action='find_action',
            class_name=['宝箱','开宝箱'],
            success_criteria={

            }
        ),
        # 传送门教学
        TutorialStep(
            name="传送门教学",
            hint="传送门",
            valid_action='find_action',
            class_name=["传送门",None],
            success_criteria={

            }
        )
    ]
    
    @classmethod
    def find_tutorial_step(cls, hit_text: str) -> Optional[TutorialStep]:
        """从OCR文本匹配对应的教程步骤对象
        
        Args:
            hit_text: OCR识别的文本
        
        Returns:
            匹配的TutorialStep对象，未匹配返回None
        """
        best_match = None
        max_score = 0
        
        for step in cls._STEPS:
            score = step.match_score(hit_text)
            
            if score > max_score:
                max_score = score
                best_match = step

        if max_score >= 50:  # 设置匹配阈值
            return best_match
        
        logger.warning("未找到匹配的教程步骤")
        return None