# 庖丁 · 可进化的记忆技能库（paoding-skillforge）

[![治理工具链](https://img.shields.io/badge/%E6%B2%BB%E7%90%86%E5%B7%A5%E5%85%B7%E9%93%BE-%E5%8D%81%E4%BA%8C%E4%BB%93%E4%B8%BB%E9%93%BE-blue)](https://www.huodouai.com/whitepaper/governance-toolchain-20261230.html)

<!-- mcp-name: io.github.tanbopiao/paoding-skillforge -->

> 庖丁解牛，技进乎道。技能不是天生的，是在一次次成功与失败中磨出来的。

轻量化复刻 [MemSkill](https://gitcode.com/gh_mirrors/me/MemSkill)（NeurIPS'26 开源）的核心机制：**用数据驱动的记忆技能体系替代手工记忆操作**。纯标准库 Python 实现，零第三方运行时依赖。

## 核心机制

| 机制 | 说明 | 对应 MemSkill 概念 |
|------|------|--------------------|
| 技能库 `SkillLibrary` | 技能注册、检索、统计，含**禁重复清单** | Skill Library |
| Controller | 按关键词匹配度与历史成功率选择并组合技能 | Controller |
| Designer | 从失败案例聚类中进化技能：精化既有技能或归纳新技能 | Designer |
| 快照回滚 `SnapshotStore` | 每轮进化前可存快照，坏进化可回退 | Snapshot Rollback |
| 禁重复清单 | 同签名提议只做一次，防止技能库倒退与膨胀 | No-repeat List |

与原作的差异（诚实的边界）：
- 聚类简化为**规则化统计**（错误签名归一化），不依赖向量模型；
- 技能执行交由调用方注入的 runner，本库只管选择、记账与进化；
- 面向轻量嵌入场景，不追求原作的基准分数。

## 快速上手

```python
from paoding_skillforge import Skill, SkillLibrary, Controller, Designer, FailureCase, SnapshotStore

lib = SkillLibrary()
lib.register(Skill(name="summarize", description="摘要记忆",
                   keywords=["summarize"], steps=["取记忆", "压缩", "回写"]))

ctl = Controller(lib)
plan = ctl.execute("summarize this memory", runner=my_runner)  # my_runner(skill, task) -> (ok, detail)

d = Designer(lib, min_support=2)
d.observe(FailureCase(task="summarize memory", detail="token limit exceeded", skill="summarize"))
report = d.evolve()   # 失败聚类 → 精化既有技能或归纳新技能

store = SnapshotStore(".paoding-snapshots")
store.snapshot(lib, note="before evolve")   # 进化前存快照
store.rollback(lib)                          # 坏进化可回退
```

## MCP 服务

内置 stdio JSON-RPC MCP 服务（纯标准库，不依赖 mcp SDK）：

```bash
python -m paoding_skillforge.mcp_server
```

工具：`list_skills` / `add_skill` / `record_failure` / `evolve` / `snapshot` / `rollback`。

## 自测

```bash
python -m paoding_skillforge.selftest
```

## 归属与生存轨迹

- 理念来源：MemSkill（NeurIPS'26 开源，数据驱动的记忆技能体系；LoCoMo 上超最强基线 6 分以上，技能库跨基准免重训迁移）。
- 本项目为其核心机制的独立轻量化复刻，非官方实现；原作归其作者所有。
- 由元极恒一「前沿架构生长产线」建仓入列。

## 许可

MIT

<!-- ECOSYSTEM:START -->
---
**生态导航**：本作品属于 [元枢工具货架](https://github.com/tanbopiao)（44 件 MCP，自动聚合）。
同门：[tanze](https://github.com/tanbopiao/tanze)（深研） · [pialuo](https://github.com/tanbopiao/pialuo)（网页提取） · [wengu](https://github.com/tanbopiao/wengu)（跨会话记忆） · [jiwei](https://github.com/tanbopiao/jiwei)（像素特效） · [constraint-runtime](https://github.com/tanbopiao/constraint-runtime)（约束治理） · [agent-eval-engine](https://github.com/tanbopiao/agent-eval-engine)（可验证评测） · [全部作品](https://github.com/tanbopiao)
<!-- ECOSYSTEM:END -->
