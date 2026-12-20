# code · D9-成本与性能 实验代码

> 实验清单见 [../README.md](../README.md) 第 5 节。
> 代码约定见 [../../AGENTS.md](../../AGENTS.md) 第 5 节，本分支专属约束见 [../AGENTS.md](../AGENTS.md)。

## 约定

```python
"""
D9 / {子域编号} — 实验名
验证：这张卡想验证的那一个结论
跑法：python deep-dives/D9-成本与性能/code/{文件}.py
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

- [x] `01_cost_model.py` —— 一次任务的 token / 延迟 / 成本构成拆解〔机制模拟〕
- [x] `02_model_router.py` —— 大小模型路由 + 路由错误的兜底〔机制模拟〕
- [x] `03_prompt_cache.py` —— prompt cache 命中率测试与优化〔机制模拟〕
- [x] `04_semantic_cache.py` —— 语义缓存 + 失效处理〔机制模拟〕
- [x] `05_budget_guard.py` —— 预警 + 硬上限 + 降级策略〔机制模拟〕
- [x] `06_latency_opt.py` —— 流式 + 并行工具调用对 p95 的影响〔机制模拟〕
