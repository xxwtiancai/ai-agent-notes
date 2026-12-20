# code · D5-上下文工程 实验代码

> 实验清单见 [../README.md](../README.md) 第 5 节。
> 代码约定见 [../../AGENTS.md](../../AGENTS.md) 第 5 节，本分支专属约束见 [../AGENTS.md](../AGENTS.md)。

## 约定

```python
"""
D5 / {子域编号} — 实验名
验证：这张卡想验证的那一个结论
跑法：python deep-dives/D5-上下文工程/code/{文件}.py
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

- [x] `01_context_budget.py` —— 六类内容的 token 分布统计 + 预算表生成〔机制模拟〕
- [x] `02_compression.py` —— 四手段实现 + 不可压缩清单 + 自测"关键约束不丢"〔机制模拟〕
- [x] `03_position_effect.py` —— 把同一约束放头/中/尾，量化效果差异〔机制模拟〕
- [x] `04_notes_externalize.py` —— 结构化笔记 + 上下文只留指针〔机制模拟〕
- [x] `05_subagent_isolation.py` —— 子 Agent 隔离 vs 共享的 token 与效果对比〔机制模拟〕
- [x] `06_jit_retrieval.py` —— JIT 检索 vs 前置注入的效果与成本对比〔机制模拟〕
- [x] `07_pollution_diag.py` —— 构造上下文污染与工具污染，输出可观测信号〔机制模拟〕
