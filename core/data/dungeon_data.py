from dataclasses import dataclass, field
from typing import List, Dict, Optional, Pattern
import re

find_task="find"
combat_task="combat"

@dataclass
class DungeonStep:
    """地牢步骤数据模型"""
    name: str                           # 步骤名称
    task_type: str                    # 任务类型
    hint_pattern: Pattern               # 提示文本匹配模式
    class_name: str  # 寻找的class_name,比如 机关
    flag_class_name: str   # 找到的标志class_name,比如 "操作“
    success: dict  # 成功的标志，比如 hint= 传送门已开启
    description:str #步骤描述
    complete:bool = False # 完成标志

@dataclass
class DungeonData:
    """地牢数据管理类"""
    steps: List[DungeonStep] = field(default_factory=list)
    hint_to_step_map: Dict[str, DungeonStep] = field(default_factory=dict)
    
    def __post_init__(self):
        """初始化时创建默认的步骤"""
        self._initialize_default_steps()

    def _initialize_default_steps(self):
        """初始化默认的地牢步骤"""
        self.steps = [
            DungeonStep(
                name="寻找机关",
                task_type=find_task,
                hint_pattern=re.compile(r'.*使用.*[开|机关].*才能.*'),
                class_name="机关",
                flag_class_name="操作",
                description="寻找并操作机关以打开门",
                success={
                    'hint': "传送门已开启"
                },
                complete=False
            ),
            DungeonStep(
                name="清怪",
                task_type=combat_task,
                hint_pattern=re.compile(r'必须消灭所有怪物，门才会激活'),
                class_name="怪物",
                flag_class_name="操作",
                description="进入战斗",
                success={
                    'hint': "连接下一区域的门已经激活"
                },
                complete=False
            ),
            DungeonStep(
                name="寻找保护石",
                task_type=find_task,
                hint_pattern=re.compile(r'必须先解除与之配对的另一块保护石的封印，才能移动此保护石'),
                class_name="保护石",
                flag_class_name="操作",
                description="寻找并操作保护石",
                success={
                    'hint': re.compile(r'.*印已消失.*解除封闭.*')
                },
                complete=False
            ),

        ]
    

    def get_step_by_hint(self, hint: str,current_step:DungeonStep) -> Optional[DungeonStep]:
        """
        根据提示文本获取对应的地牢步骤
        Args:
            hint: OCR识别到的提示文本
        Returns:
            匹配的DungeonStep对象，未匹配返回None
        """
        if not hint:
            return None
        # 遍历所有步骤，查找匹配的提示模式
        for step in self.steps:
            if step.hint_pattern.match(hint):
                return step
        return None
