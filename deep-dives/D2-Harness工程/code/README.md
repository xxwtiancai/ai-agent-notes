# code · D2-Harness工程 实验代码

> 实验清单见 [../README.md](../README.md) 第 5 节。
> 代码约定见 [../../AGENTS.md](../../AGENTS.md) 第 5 节，本分支专属约束见 [../AGENTS.md](../AGENTS.md)。

## 约定

```python
"""
D2 / {子域编号} — 实验名
验证：这张卡想验证的那一个结论
跑法：python deep-dives/D2-Harness工程/code/{文件}.py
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

- [x] `01_mini_harness.py` —— **集大成**：事件日志 + 预算护栏 + 策略管道 + compaction〔机制模拟〕
- [x] `02_event_log_replay.py` —— 事件溯源、replay、resume、分叉〔机制模拟〕
- [x] `03_policy_pipeline.py` —— 校验 → 权限 → 审批 → 沙箱 → 裁剪 → 审计〔机制模拟〕
- [x] `04_context_scheduler.py` —— 组装顺序、注入预算、压缩触发〔机制模拟〕
- [x] `05_loop_guard.py` —— 死循环三层检测 + 三档恢复〔机制模拟〕
- [x] `06_model_adapter.py` —— 统一 LLM API，抹平两个模型的工具调用差异〔机制模拟〕
