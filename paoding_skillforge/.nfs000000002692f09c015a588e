"""Controller：为任务选择并组合技能。

Controller 不执行任务本身——它只回答「这个任务该用哪些技能、按什么
顺序」。执行交给调用方注入的 runner，执行结果回写技能统计，
供 Designer 下一轮进化使用。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from .core import Skill, SkillLibrary

Runner = Callable[[Skill, str], Tuple[bool, str]]


@dataclass
class ExecutionPlan:
    """一次任务执行的技能组合。"""

    task: str
    skills: List[Skill] = field(default_factory=list)
    results: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return bool(self.results) and all(r["ok"] for r in self.results)


class Controller:
    """按关键词匹配度与历史成功率选择技能。"""

    def __init__(self, library: SkillLibrary, *, min_rate: float = 0.0) -> None:
        self.library = library
        self.min_rate = min_rate

    def score(self, skill: Skill, task: str) -> float:
        """匹配分 = 关键词命中数 * 2 + 成功率；无命中为 0。"""
        t = task.lower()
        hits = sum(1 for k in skill.keywords if k.lower() in t)
        if hits == 0:
            return 0.0
        return hits * 2.0 + skill.success_rate

    def select(self, task: str, *, top_k: int = 3) -> List[Skill]:
        scored = [(self.score(s, task), s) for s in self.library.all()]
        scored = [(sc, s) for sc, s in scored if sc > 0 and s.success_rate >= self.min_rate]
        scored.sort(key=lambda p: (-p[0], -p[1].success_rate))
        return [s for _, s in scored[:top_k]]

    def execute(self, task: str, runner: Runner, *, top_k: int = 3) -> ExecutionPlan:
        """选择技能并依次执行；任一技能失败即止（后续技能不再消耗）。"""
        plan = ExecutionPlan(task=task, skills=self.select(task, top_k=top_k))
        for skill in plan.skills:
            skill.record(False)  # 先记账，成功后修正，异常路径不漏账
            try:
                ok, detail = runner(skill, task)
            except Exception as e:  # runner 抛错按失败计
                ok, detail = False, f"{type(e).__name__}: {e}"
            if ok:
                skill.successes += 1
                skill.failures -= 1  # 修正先记的失败账
            plan.results.append({"skill": skill.name, "ok": bool(ok), "detail": detail})
            if not ok:
                break
        return plan
