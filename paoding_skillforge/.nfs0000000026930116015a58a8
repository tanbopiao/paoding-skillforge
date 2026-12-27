"""Designer：从失败案例中进化技能库。

MemSkill 的核心洞见：技能库不该靠人手写维护，而应由失败案例驱动——
失败聚类暴露共性缺口，缺口要么精化既有技能（追加经验注记），
要么催生新技能。本模块把聚类简化为规则化统计（错误签名归一化），
保持纯标准库。

防倒退两道闸：
1. 禁重复清单——同签名提议只做一次，被否决的不再重提；
2. 已有技能精化优先——能精化不新建，防止技能库膨胀。
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .core import Skill, SkillLibrary

_SIGNATURE_STRIP = re.compile(r"\d+|0x[0-9a-f]+|/[\w./-]+|'[^']*'|\"[^\"]*\"")


def failure_signature(detail: str) -> str:
    """错误签名：去数字、路径、引号串后归一化，聚类同型失败。"""
    s = _SIGNATURE_STRIP.sub(" ", detail or "")
    return re.sub(r"\s+", " ", s).strip().lower()


@dataclass
class FailureCase:
    """一次失败记录：任务、失败技能（可空）、错误详情。"""

    task: str
    detail: str
    skill: Optional[str] = None


@dataclass
class EvolutionReport:
    """一轮进化的结果清单。"""

    refined: List[str] = field(default_factory=list)   # 精化的既有技能
    created: List[str] = field(default_factory=list)   # 新建技能
    skipped: List[str] = field(default_factory=list)   # 禁重复/支持度不足跳过

    def to_dict(self) -> Dict[str, Any]:
        return {"refined": list(self.refined), "created": list(self.created),
                "skipped": list(self.skipped)}


class Designer:
    def __init__(self, library: SkillLibrary, *, min_support: int = 2) -> None:
        self.library = library
        self.min_support = min_support
        self._failures: List[FailureCase] = []

    def observe(self, case: FailureCase) -> None:
        self._failures.append(case)

    def pending(self) -> int:
        return len(self._failures)

    def evolve(self, *, top_keywords: int = 3) -> EvolutionReport:
        """对累计失败案例做一轮聚类进化，返回报告并清空已处理案例。"""
        report = EvolutionReport()
        clusters: Counter = Counter()
        examples: Dict[str, List[FailureCase]] = {}
        for c in self._failures:
            sig = failure_signature(c.detail)
            if not sig:
                continue
            clusters[sig] += 1
            examples.setdefault(sig, []).append(c)

        for sig, support in clusters.most_common():
            if support < self.min_support:
                report.skipped.append(f"support<{self.min_support}: {sig[:24]}")
                continue
            if self.library.is_banned(sig):
                report.skipped.append(f"banned: {sig[:24]}")
                continue
            # 尝试精化：找关键词与失败案例任务最重叠的既有技能
            target = self._best_match(examples[sig])
            if target is not None:
                note = f"失败聚类（{support}例）：{examples[sig][0].detail[:80]}"
                if note not in target.guidance:
                    target.guidance.append(note)
                report.refined.append(target.name)
                self.library.ban(sig, f"refined:{target.name}")
            else:
                skill = self._propose(sig, examples[sig], support, top_keywords)
                if skill is None:
                    report.skipped.append(f"no-keywords: {sig[:24]}")
                    self.library.ban(sig, "no-keywords")
                    continue
                self.library.register(skill)
                report.created.append(skill.name)
                self.library.ban(sig, f"created:{skill.name}")
        self._failures = [c for c in self._failures
                          if failure_signature(c.detail) not in clusters or clusters[failure_signature(c.detail)] < self.min_support]
        return report

    def _best_match(self, cases: List[FailureCase]) -> Optional[Skill]:
        """失败案例若命中既有技能的适用域，优先精化该技能。"""
        for c in cases:
            if c.skill:
                s = self.library.get(c.skill)
                if s is not None:
                    return s
        for c in cases:
            for s in self.library.all():
                if any(k.lower() in c.task.lower() for k in s.keywords):
                    return s
        return None

    def _propose(self, sig: str, cases: List[FailureCase], support: int,
                 top_keywords: int) -> Optional[Skill]:
        """从失败案例归纳新技能；无关键词证据则不硬造。"""
        words: Counter = Counter()
        for c in cases:
            for w in re.findall(r"[\w\u4e00-\u9fff]{2,}", c.task.lower()):
                words[w] += 1
        keywords = [w for w, _ in words.most_common(top_keywords)]
        if not keywords:
            return None
        name = "auto-" + "-".join(keywords[:2]) + "-" + sig[:6]
        steps = [
            f"任务出现关键词 {keywords} 时，先复核失败案例共性：{cases[0].detail[:60]}",
            "按既有技能步骤执行；执行前先检查 guidance 中的失败注记",
            "执行后如实记账，失败案例继续交 Designer 聚类",
        ]
        return Skill(
            name=name,
            description=f"由 {support} 例失败聚类自动归纳（签名 {sig[:8]}）",
            keywords=keywords,
            steps=steps,
        )
