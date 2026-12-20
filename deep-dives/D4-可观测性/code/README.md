# code · D4-可观测性 实验代码

> 实验清单见 [../README.md](../README.md) 第 5 节。
> 代码约定见 [../../AGENTS.md](../../AGENTS.md) 第 5 节，本分支专属约束见 [../AGENTS.md](../AGENTS.md)。

## 约定

```python
"""
D4 / {子域编号} — 实验名
验证：这张卡想验证的那一个结论
跑法：python deep-dives/D4-可观测性/code/{文件}.py
依赖：只允许 openai / anthropic / pydantic / httpx / rich 等基础库
"""
```

- 必须能独立跑，顶部写清"验证什么"
- 用 `assert` 或打印表格自测，不要只 print
- 密钥从环境变量读，绝不硬编码
- 单文件 ≤ 150 行，超了说明该拆
- **禁止 import agent 框架**（唯一例外：`code/framework-ref/`，且必须注明用途）

## 实验清单

**实验性质**：除标注「真实子进程」者外，其余实验均为**确定性机制模拟**（纯标准库、不调用真实模型 API；文中数字为示例/估算，不是线上实测基准）。

- [x] `01_tracing.py` —— event / span / trace 三层最小实现〔机制模拟〕
- [x] `02_schema.py` —— 轨迹 Schema + 全量留存 + 脱敏〔机制模拟〕
- [x] `03_cost_attribution.py` —— 按任务 / 用户 / 版本归因，输出最贵环节〔机制模拟〕
- [x] `04_failure_taxonomy.py` —— 五类失败分类器 + 定位手册速查表〔机制模拟〕
- [x] `05_replay.py` —— 轨迹回放与决策链重放〔机制模拟〕
- [x] `06_alert.py` —— 告警指标与噪声控制〔机制模拟〕
- [x] `07_badcase_to_dataset.py` —— 轨迹转评测用例〔机制模拟〕
