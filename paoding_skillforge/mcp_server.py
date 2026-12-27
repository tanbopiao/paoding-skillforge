"""庖丁 MCP stdio 服务：把技能库进化能力暴露为 MCP 工具。

JSON-RPC 2.0 over stdio，纯标准库实现（不依赖 mcp SDK）。
工具：list_skills / add_skill / record_failure / evolve / snapshot / rollback。
"""

from __future__ import annotations

import json
import sys
from typing import Any, Dict, List

from .core import Skill, SkillLibrary
from .controller import Controller
from .designer import Designer, FailureCase
from .snapshot import SnapshotStore

TOOLS = [
    {"name": "list_skills", "description": "列出技能库全部技能与统计",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "add_skill", "description": "注册新技能（重名拒绝）",
     "inputSchema": {"type": "object", "properties": {
         "name": {"type": "string"}, "description": {"type": "string"},
         "keywords": {"type": "array", "items": {"type": "string"}},
         "steps": {"type": "array", "items": {"type": "string"}}},
         "required": ["name", "description"]}},
    {"name": "record_failure", "description": "记录一条失败案例，供 Designer 聚类",
     "inputSchema": {"type": "object", "properties": {
         "task": {"type": "string"}, "detail": {"type": "string"},
         "skill": {"type": "string"}}, "required": ["task", "detail"]}},
    {"name": "evolve", "description": "对累计失败案例做一轮聚类进化（精化或新建技能）",
     "inputSchema": {"type": "object", "properties": {
         "min_support": {"type": "integer", "minimum": 1}}}},
    {"name": "snapshot", "description": "保存技能库快照",
     "inputSchema": {"type": "object", "properties": {"note": {"type": "string"}}}},
    {"name": "rollback", "description": "回滚技能库到指定快照版本",
     "inputSchema": {"type": "object", "properties": {
         "version": {"type": "integer"}, "root": {"type": "string"}}}},
]


class PaodingServer:
    def __init__(self, library: SkillLibrary, snapshot_root: str = ".paoding-snapshots") -> None:
        self.library = library
        self.designer = Designer(library)
        self.store = SnapshotStore(snapshot_root)

    # ---- tool impls -------------------------------------------------
    def _list_skills(self, args: Dict[str, Any]) -> List[Dict[str, Any]]:
        return [s.to_dict() for s in self.library.all()]

    def _add_skill(self, args: Dict[str, Any]) -> Dict[str, Any]:
        s = self.library.register(Skill(
            name=args["name"], description=args.get("description", ""),
            keywords=list(args.get("keywords", [])), steps=list(args.get("steps", []))))
        return {"registered": s.name}

    def _record_failure(self, args: Dict[str, Any]) -> Dict[str, Any]:
        self.designer.observe(FailureCase(
            task=args["task"], detail=args["detail"], skill=args.get("skill")))
        return {"pending": self.designer.pending()}

    def _evolve(self, args: Dict[str, Any]) -> Dict[str, Any]:
        if "min_support" in args:
            self.designer.min_support = int(args["min_support"])
        return self.designer.evolve().to_dict()

    def _snapshot(self, args: Dict[str, Any]) -> Dict[str, Any]:
        return {"version": self.store.snapshot(self.library, note=args.get("note", ""))}

    def _rollback(self, args: Dict[str, Any]) -> Dict[str, Any]:
        return {"rolled_back_to": self.store.rollback(self.library, args.get("version"))}

    # ---- jsonrpc dispatch -------------------------------------------
    def handle(self, req: Dict[str, Any]) -> Dict[str, Any]:
        method = req.get("method", "")
        rid = req.get("id")
        if method == "initialize":
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "paoding-skillforge", "version": "0.1.0"}}}
        if method == "notifications/initialized":
            return {}
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
        if method == "tools/call":
            name = req["params"]["name"]
            args = req["params"].get("arguments", {})
            handler = getattr(self, f"_{name}", None)
            if handler is None:
                return {"jsonrpc": "2.0", "id": rid, "error": {
                    "code": -32601, "message": f"unknown tool: {name}"}}
            try:
                result = handler(args)
            except Exception as e:
                return {"jsonrpc": "2.0", "id": rid, "result": {
                    "content": [{"type": "text", "text": f"error: {type(e).__name__}: {e}"}],
                    "isError": True}}
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]}}
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": method}}

    def serve(self) -> None:
        """主循环：逐行读 JSON-RPC 请求，逐行写响应。"""
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
            except json.JSONDecodeError:
                continue
            resp = self.handle(req)
            if resp:
                sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
                sys.stdout.flush()


if __name__ == "__main__":
    import os
    lib = SkillLibrary()
    if os.path.exists(".paoding-library.json"):
        lib = SkillLibrary.load_json(open(".paoding-library.json", encoding="utf-8").read())
    PaodingServer(lib).serve()
