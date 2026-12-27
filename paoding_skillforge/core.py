"""庖丁核心：技能与技能库。

「庖丁解牛」——技进乎道：技能不是天生的，是在一次次成功与失败中
磨出来的。本模块提供技能数据结构与技能库（含禁重复清单）。

纯标准库实现，无任何第三方运行时依赖。
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Skill:
    """一条可执行的记忆操作技能。

    attributes:
        name: 技能名（库内唯一）。
        description: 技能说明。
        keywords: 适用场景关键词，Controller 据此匹配任务。
        steps: 执行步骤（有序文本），执行方按步骤操作。
        guidance: Designer 从失败案例中学到的经验注记（只增不删）。
        uses / successes / failures: 使用统计。
    """

    name: str
    description: str
    keywords: List[str] = field(default_factory=list)
    steps: List[str] = field(default_factory=list)
    guidance: List[str] = field(default_factory=list)
    uses: int = 0
    successes: int = 0
    failures: int = 0

    @property
    def success_rate(self) -> float:
        return self.successes / self.uses if self.uses else 0.0

    def record(self, ok: bool) -> None:
        self.uses += 1
        if ok:
            self.successes += 1
        else:
            self.failures += 1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "keywords": list(self.keywords),
            "steps": list(self.steps),
            "guidance": list(self.guidance),
            "uses": self.uses,
            "successes": self.successes,
            "failures": self.failures,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Skill":
        return cls(
            name=d["name"],
            description=d.get("description", ""),
            keywords=list(d.get("keywords", [])),
            steps=list(d.get("steps", [])),
            guidance=list(d.get("guidance", [])),
            uses=int(d.get("uses", 0)),
            successes=int(d.get("successes", 0)),
            failures=int(d.get("failures", 0)),
        )


class DuplicateSkillError(ValueError):
    """技能名重复注册。"""


class SkillLibrary:
    """技能库：注册、检索、禁重复清单。

    禁重复清单（no-repeat list）：记录曾被否决或已存在的技能签名，
    Designer 再次提议同签名技能时直接拒绝，防止技能库倒退与膨胀。
    """

    def __init__(self) -> None:
        self._skills: Dict[str, Skill] = {}
        self._no_repeat: Dict[str, str] = {}  # signature -> reason

    def register(self, skill: Skill, *, force: bool = False) -> Skill:
        if not force and skill.name in self._skills:
            raise DuplicateSkillError(f"skill already registered: {skill.name}")
        self._skills[skill.name] = skill
        return skill

    def get(self, name: str) -> Optional[Skill]:
        return self._skills.get(name)

    def all(self) -> List[Skill]:
        return list(self._skills.values())

    def remove(self, name: str) -> bool:
        return self._skills.pop(name, None) is not None

    def ban(self, signature: str, reason: str) -> None:
        """把一个技能签名加入禁重复清单。"""
        self._no_repeat[self.signature_of(signature)] = reason

    def is_banned(self, signature: str) -> bool:
        return self.signature_of(signature) in self._no_repeat

    def banned(self) -> Dict[str, str]:
        return dict(self._no_repeat)

    @staticmethod
    def signature_of(text: str) -> str:
        return hashlib.sha256(text.strip().lower().encode("utf-8")).hexdigest()[:16]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "skills": [s.to_dict() for s in self._skills.values()],
            "no_repeat": dict(self._no_repeat),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "SkillLibrary":
        lib = cls()
        for sd in d.get("skills", []):
            lib.register(Skill.from_dict(sd))
        lib._no_repeat = dict(d.get("no_repeat", {}))
        return lib

    def dump_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=1)

    @classmethod
    def load_json(cls, text: str) -> "SkillLibrary":
        return cls.from_dict(json.loads(text))
