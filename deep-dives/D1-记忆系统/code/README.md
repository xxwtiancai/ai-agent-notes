# code · D1-记忆系统 实验代码

> 实验清单见 [../README.md](../README.md) 第 5 节。
> 代码约定见 [../../AGENTS.md](../../AGENTS.md) 第 5 节，本分支专属约束见 [../AGENTS.md](../AGENTS.md)。

## 约定

```python
"""
D1 / {子域编号} — 实验名
验证：这张卡想验证的那一个结论
跑法：python deep-dives/D1-记忆系统/code/{文件}.py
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

- [x] `01_layers.py` —— 分层记忆的最小实现（工作 / 短期 / 长期）〔机制模拟〕
- [x] `02_write_policy.py` —— 10 条写入判据 + 反例演示〔机制模拟〕
- [x] `03_recall_policy.py` —— query 补全 + 阈值 + 时间衰减 + 防污染〔机制模拟〕
- [x] `04_governance.py` —— 溯源 / 过期 / 纠错 / 用户可见〔机制模拟〕
- [x] `05_ablation.py` —— **消融实验**：关掉长期记忆，对比任务成功率〔机制模拟〕
