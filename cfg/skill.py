from dataclasses import dataclass, field
from typing import Dict, Any
from enum import Enum


class SkillType(Enum):
    BURST = '爆发'  # 爆发型技能
    DPS = '输出'  # 持续输出技能
    BUFF = '增益'  # 属性增益技能
    DASH = '突进'  # 位移技能
    HEAL = '治疗'  # 治疗技能
    CONTROL = '控制'  # 控制技能
    DEFENSE = '防御'  # 防御技能


@dataclass
class SkillData:
    type: str = ''  # 技能类型
    damage: float = 0.0  # 技能伤害
    movement: float = 0.0  # 技能移动距离
    cooldown: float = 0.0  # 技能冷却时间
    heal: float = 0.0  # 技能治疗效果
    buff: float = 0.0  # 技能增益效果
    shield: float = 0.0  # 技能护盾效果
    control: float = 0.0  # 技能控制效果

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'type': self.type,
            'damage': self.damage,
            'movement': self.movement,
            'cooldown': self.cooldown,
            'heal': self.heal,
            'buff': self.buff,
            'shield': self.shield,
            'control': self.control
        }


@dataclass
class SkillConfig:
    data: SkillData = field(default_factory=SkillData)


SKILLS_CONFIG = {
    '爆发': SkillConfig(
        data=SkillData(
            type='爆发',
            damage=5,
            cooldown=4,
            movement=0.1,
            heal=0.1,
            buff=0.1,
            shield=0.1,
            control=0.1
        )
    ),
    '突进': SkillConfig(
        data=SkillData(
            type='突进',
            damage=3,
            movement=3,
            cooldown=3,
            heal=0.1,
            buff=0.1,
            shield=0.1,
            control=0.1
        )
    ),

    '输出': SkillConfig(
        data=SkillData(
            type='输出',
            damage=3.5,
            cooldown=1,
            movement=0.5,
            heal=0.1,
            buff=0.1,
            shield=0.1,
            control=0.1
        )
    ),
    '治疗': SkillConfig(
        data=SkillData(
            type='治疗',
            heal=5,
            cooldown=5,
            damage=0.1,
            buff=0.1,
            shield=0.1,
            control=0.1
        )
    ),
    '控制': SkillConfig(
        data=SkillData(
            type='控制',
            damage=1.2,
            control=5,
            cooldown=3,
            heal=0.1,
            buff=0.1,
            shield=0.1,
            movement=0.1
        )
    ),
    '增益': SkillConfig(
        data=SkillData(
            type='增益',
            buff=5,
            cooldown=5,
            heal=0.1,
            damage=0.1,
            shield=0.1,
            control=0.1,
            movement=0.1
        )
    ),
    '防御': SkillConfig(
        data=SkillData(
            type='防御',
            shield=5,
            damage=0.1,
            cooldown=4,
            heal=0.1,
            buff=0.1,
            movement=0,
            control=0.1
        )
    ),
}
# 定义类常量
COMMON_ORDER=['爆发_就绪', '突进_就绪', '输出_就绪', '控制_就绪', '增益_就绪', '治疗_就绪', '防御_就绪']


FIX_ACTIONS = ['攻击', '闪避按钮', '特殊攻击', '锁定', '跳跃']
FIX_ACTION_MAPPING = {
    '': 0,
    '闪避按钮': 1,
    '攻击': 2,
    '锁定': 3,
    '跳跃': 4,
    '特殊攻击': 5,
}
SKILL_ACTIONS = ['爆发_就绪', '爆发_冷却', '输出_就绪', '输出_冷却', '增益_就绪', '增益_冷却',
                 '突进_就绪', '突进_冷却', '治疗_就绪', '治疗_冷却', '控制_就绪', '控制_冷却',
                 '防御_就绪', '防御_冷却']
SKILLS= ['爆发', '输出', '增益', '突进', '治疗', '控制', '防御']
SKILL_MAPPING = {
    '': 0,
    '输出': 1,
    '控制': 2,
    '突进': 3,
    '治疗': 4,
    '增益': 5,
    '防御': 6,
    '爆发': 7
}