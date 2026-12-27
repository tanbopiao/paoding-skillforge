"""庖丁自测：python -m paoding_skillforge.selftest 跑全量断言。"""

from __future__ import annotations

import json
import tempfile

from .core import DuplicateSkillError, Skill, SkillLibrary
from .controller import Controller
from .designer import Designer, FailureCase, failure_signature
from .snapshot import SnapshotStore

CHECKS = []


def check(name):
    def deco(fn):
        CHECKS.append((name, fn))
        return fn
    return deco


@check("技能注册与重名拒绝")
def t_register():
    lib = SkillLibrary()
    lib.register(Skill(name="s1", description="d", keywords=["k"]))
    try:
        lib.register(Skill(name="s1", description="d2"))
        raise AssertionError("duplicate not rejected")
    except DuplicateSkillError:
        pass


@check("禁重复清单生效")
def t_ban():
    lib = SkillLibrary()
    lib.ban("some proposal", "test")
    assert lib.is_banned("some proposal")
    assert not lib.is_banned("other")


@check("Controller 关键词选择与成功率排序")
def t_select():
    lib = SkillLibrary()
    a = lib.register(Skill(name="a", description="", keywords=["summarize"]))
    b = lib.register(Skill(name="b", description="", keywords=["summarize", "memory"]))
    a.record(True); a.record(True)
    b.record(True); b.record(False)
    ctl = Controller(lib)
    picked = ctl.select("please summarize memory")
    assert [s.name for s in picked][0] == "b", picked  # 双命中优先
    assert ctl.select("unrelated task") == []


@check("Controller 执行记账与失败即止")
def t_execute():
    lib = SkillLibrary()
    s1 = lib.register(Skill(name="s1", description="", keywords=["t"]))
    s2 = lib.register(Skill(name="s2", description="", keywords=["t"]))
    ctl = Controller(lib)

    def runner(skill, task):
        return (skill.name == "s1", "ok" if skill.name == "s1" else "boom")

    plan = ctl.execute("do t", runner)
    assert plan.skills[0].name == "s1" and plan.results[0]["ok"] is True
    assert s1.uses == 1 and s1.successes == 1 and s1.failures == 0

    def runner2(skill, task):
        return (False, "timeout error")

    plan2 = ctl.execute("do t", runner2)
    assert plan2.ok is False
    assert len(plan2.results) == 1  # 失败即止，s2 未消耗
    assert s1.failures == 1


@check("Designer 失败聚类精化既有技能")
def t_refine():
    lib = SkillLibrary()
    lib.register(Skill(name="sum", description="", keywords=["summarize"]))
    d = Designer(lib, min_support=2)
    d.observe(FailureCase(task="summarize memory", detail="token limit exceeded", skill="sum"))
    d.observe(FailureCase(task="summarize notes", detail="token limit 128 exceeded", skill="sum"))
    rep = d.evolve()
    assert rep.refined == ["sum"], rep.to_dict()
    assert "失败聚类" in lib.get("sum").guidance[0]
    sig = failure_signature("token limit 999 exceeded")
    assert lib.is_banned(sig)  # 同签名不再重提


@check("Designer 聚类新建技能且不重复提议")
def t_create():
    lib = SkillLibrary()
    d = Designer(lib, min_support=2)
    for detail in ("cache miss on recall", "cache miss on recall"):
        d.observe(FailureCase(task="recall memory cache", detail=detail))
    rep = d.evolve()
    assert len(rep.created) == 1, rep.to_dict()
    name = rep.created[0]
    assert lib.get(name) is not None
    # 同型失败再来一轮：禁重复清单拦截，不再新建
    d.observe(FailureCase(task="recall memory cache", detail="cache miss on recall"))
    d.observe(FailureCase(task="recall memory cache", detail="cache miss on recall"))
    rep2 = d.evolve()
    assert rep2.created == [] and any("banned" in s for s in rep2.skipped), rep2.to_dict()


@check("支持度不足跳过")
def t_support():
    lib = SkillLibrary()
    d = Designer(lib, min_support=2)
    d.observe(FailureCase(task="x", detail="weird failure one"))
    rep = d.evolve()
    assert rep.created == [] and rep.refined == []


@check("快照保存与回滚")
def t_snapshot():
    lib = SkillLibrary()
    lib.register(Skill(name="v1", description=""))
    with tempfile.TemporaryDirectory() as td:
        store = SnapshotStore(td)
        v1 = store.snapshot(lib, note="init")
        assert v1 == 1
        lib.register(Skill(name="v2", description=""))
        v2 = store.snapshot(lib, note="after evolve")
        assert v2 == 2
        store.rollback(lib, 1)
        assert lib.get("v2") is None and lib.get("v1") is not None
        store.rollback(lib)  # 缺省回最近一版
        assert lib.get("v2") is not None


@check("JSON 序列化往返")
def t_json():
    lib = SkillLibrary()
    lib.register(Skill(name="s", description="d", keywords=["k"], steps=["1"], guidance=["g"]))
    lib.record if False else None
    lib.get("s").record(True)
    lib.ban("sig-text", "reason")
    lib2 = SkillLibrary.load_json(lib.dump_json())
    assert lib2.get("s").successes == 1
    assert lib2.is_banned("sig-text")
    json.loads(lib.dump_json())  # 可解析


def main() -> int:
    passed = 0
    for name, fn in CHECKS:
        fn()
        passed += 1
        print(f"  PASS {name}")
    print(f"selftest: {passed}/{len(CHECKS)} passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
