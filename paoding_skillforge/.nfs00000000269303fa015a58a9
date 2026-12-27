"""快照与回滚：技能库进化的安全网。

Designer 进化可能引入坏技能——快照让任何一轮进化都可回退。
快照带版本号与备注，落盘为 JSON，纯标准库。
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from .core import SkillLibrary


class SnapshotStore:
    def __init__(self, root: str) -> None:
        self.root = root
        os.makedirs(root, exist_ok=True)

    def _path(self, version: int) -> str:
        return os.path.join(self.root, f"snapshot-{version:04d}.json")

    def snapshot(self, library: SkillLibrary, note: str = "") -> int:
        """保存当前技能库快照，返回版本号（从 1 递增）。"""
        version = self.latest() + 1
        payload = {"version": version, "note": note, "library": library.to_dict()}
        with open(self._path(version), "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
        return version

    def latest(self) -> int:
        versions = self.versions()
        return versions[-1] if versions else 0

    def versions(self) -> List[int]:
        out = []
        for fn in os.listdir(self.root):
            if fn.startswith("snapshot-") and fn.endswith(".json"):
                try:
                    out.append(int(fn[9:-5]))
                except ValueError:
                    continue
        return sorted(out)

    def rollback(self, library: SkillLibrary, version: Optional[int] = None) -> int:
        """把 library 回滚到指定版本（缺省回最近一版），返回实际版本号。"""
        v = version if version is not None else self.latest()
        if v <= 0:
            raise FileNotFoundError("no snapshot to roll back to")
        path = self._path(v)
        if not os.path.exists(path):
            raise FileNotFoundError(f"snapshot {v} not found")
        with open(path, encoding="utf-8") as f:
            payload: Dict[str, Any] = json.load(f)
        restored = SkillLibrary.from_dict(payload["library"])
        library._skills = restored._skills
        library._no_repeat = restored._no_repeat
        return v
