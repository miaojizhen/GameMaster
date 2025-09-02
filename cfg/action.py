from dataclasses import field, dataclass
from typing import List, Dict, Any

ACTION_NAMES = {
    0: "move_action",
    1: "view_action",
    2: "fix_skill_action",
    3: "skill_action",
    4: "button_action",
    5: "common_action"
}

OFFSET_MAPPING = {
    '引导左': (-100, 0),
    '引导右': (100, 0),
    '引导上': (0, -80),
    '引导下': (0, 80),
    '任务标签': (200, -20),
    '任务导航': (-100, 0),
    '提升': (50, 50),
}
#8方向探测逻辑优化
directions = [
    (0, -1),  # 北
    (1, -1),  # 东北
    (1, 0),  # 东
    (1, 1),  # 东南
    (0, 1),  # 南
    (-1, 1),  # 西南
    (-1, 0),  # 西
    (-1, -1)  # 西北
]

@dataclass
class ActionConfig:
    """动作空间配置"""
    # 动作类型数量（修改为6种动作类型）
    num_action_types: int = 6  # 移动, 视角, 固定技能, 技能, 按钮, 通用控件

    # 动作类型枚举
    move_action = 0
    view_action = 1
    fix_skill_action = 2  # 新增固定技能类型
    skill_action = 3
    button_action = 4
    common_action = 5

    # 移动控制
    move_range: float = 1.0  # 移动范围[-1,1]
    move_duration_min: int = 200  # 最短持续时间（ms）
    move_duration_max: int = 1500  # 最长持续时间（ms）

    # 视角控制
    view_range: float = 1.0  # 视角范围[-1,1]
    view_duration_min: int = 300  # 最短持续时间（ms）
    view_duration_max: int = 1500  # 最长持续时间（ms）



    # ✅ 新增固定技能配置（与fix_actions处理改进记录4e42881c保持一致）
    fix_skills: List[str] = field(default_factory=lambda: ['攻击', '闪避按钮', '特殊攻击', '锁定', '跳跃'])
    fix_skill_map: Dict[str, int] = field(init=False)

    chat_order=['确定','确认']
    # 弹窗性质的控件，需要优先点击
    pop_common = ['引导左', '引导右', '引导上', '引导下', '跳过']
    # 关闭按钮单独处理
    # 需要点击的buttons
    click_buttons = ['进入', '确定', '使用', '是', '确认','全部使用']
    # 带偏移量的点击控件
    click_offset = ['引导左', '引导右', '引导上', '引导下','任务标签','任务导航','提升']
    # 需要点击的commons
    click_commons = ['接任务', '做任务', '交任务',  '前往', '对话', '跳过',  '入场', '拾取', '操作','返回村庄']

    click_dungeons = ['开宝箱', '拾取', '操作']

    close_page = ['技能', '关闭页面', '关闭任务']

