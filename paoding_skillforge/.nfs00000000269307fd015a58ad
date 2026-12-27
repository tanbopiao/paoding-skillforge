"""庖丁 · 可进化的记忆技能库（轻量化复刻）。

理念来源：MemSkill（NeurIPS'26 开源，数据驱动的记忆技能体系）。
本项目为其核心机制的纯标准库轻量化复刻：技能库 + Controller 选择
组合 + Designer 从失败案例进化技能 + 快照回滚 + 禁重复清单。
"""

from .core import DuplicateSkillError, Skill, SkillLibrary
from .controller import Controller, ExecutionPlan
from .designer import Designer, EvolutionReport, FailureCase, failure_signature
from .snapshot import SnapshotStore

__version__ = "0.1.0"

__all__ = [
    "Skill", "SkillLibrary", "DuplicateSkillError",
    "Controller", "ExecutionPlan",
    "Designer", "EvolutionReport", "FailureCase", "failure_signature",
    "SnapshotStore",
    "__version__",
]
