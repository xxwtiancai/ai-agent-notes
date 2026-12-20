# code · D10-垂直Agent深潜 实验代码

> 实验清单见 [../README.md](../README.md) 第 5 节。
> 代码约定见 [../../AGENTS.md](../../AGENTS.md) 第 5 节，本分支专属约束见 [../AGENTS.md](../AGENTS.md)。

## 约定

```python
"""
D10 / {子域编号} — 实验名
验证：这张卡想验证的那一个结论
跑法：python deep-dives/D10-垂直Agent深潜/code/{文件}.py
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

- [x] `01_coding_agent.py` —— 最小编码 Agent：读文件 → 改 → 跑测试 → 自我修复〔真实子进程跑测试〕
- [x] `02_computer_use.py` —— 截图 → 动作 → 观察 的最小循环〔机制模拟〕
- [x] `03_deep_research.py` —— 搜索规划 + 来源评估 + 带引用报告〔机制模拟〕
- [x] `04_business_rules.py` —— 业务规则注入 + 拒答边界 + 转人工〔机制模拟〕
- [x] `05_ops_gate.py` —— 只读 / 写操作分离 + 高危审批 + 回滚〔机制模拟〕
- [x] `06_vertical_common.py` —— 跨场景的失败模式对比〔机制模拟〕
