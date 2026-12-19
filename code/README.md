# code · 最小可运行模板代码

> **原则**：每个实验都必须能独立跑起来，且**不 import 任何 agent 框架**（Day 2 之前）。
> 宁短勿全 —— 模板代码的目的是"能改坏、能验证、能带走"，不是"功能完整"。

## 目录现状（以磁盘为准，2026-12-19 核对）

```
code/
├── M01/
│   ├── workflows.py
├── M02/
│   ├── loop_guard.py
│   ├── react_agent.py
├── M03/
│   ├── mcp_server.py
│   ├── tool_output_trim.py
├── M04/
│   ├── compaction.py
├── M05/
│   ├── memory_layers.py
│   ├── write_recall_policy.py
├── M06/
│   ├── hybrid_search.py
├── M07/
│   ├── mini_harness.py
├── M08/
│   ├── langgraph_state.py
├── M09/
│   ├── budget_guard.py
│   ├── eval_harness.py
│   ├── injection_defense.py
│   ├── llm_judge.py
│   ├── tracing.py
└── README.md
```

已实现 16 个实验（上表）。

**原规划中未放进 `code/` 的 14 个实验，已在 `deep-dives/*/code/` 落地**（根 `code/` 只保留入门版的最小模板，避免两处重复造轮子；深潜版更完整、带自测与对照）：

| 原规划（根 `code/`） | 已落地位置（深潜可运行实验） |
|---|---|
| `M03/function_calling.py` | `deep-dives/D7-工具与协议生态/code/01_function_calling.py` |
| `M03/tool_robustness.py` | `deep-dives/D7-工具与协议生态/code/07_robustness.py` |
| `M03/skills_progressive.py` | `deep-dives/D7-工具与协议生态/code/05_skills_progressive.py` |
| `M04/context_budget.py` | `deep-dives/D5-上下文工程/code/01_context_budget.py` |
| `M04/notes_externalize.py` | `deep-dives/D5-上下文工程/code/04_notes_externalize.py` |
| `M04/big_result_offload.py` | `deep-dives/D5-上下文工程/code/02_compression.py`（检索外置 + 指针） |
| `M05/write_policy.py` | `deep-dives/D1-记忆系统/code/02_write_policy.py` |
| `M05/checkpoint_resume.py` | `deep-dives/D2-Harness工程/code/02_event_log_replay.py`（状态重建与恢复） |
| `M06/rerank.py` | `deep-dives/D5-上下文工程/code/06_jit_retrieval.py`（排序/按需读取） |
| `M06/rag_eval.py` | `deep-dives/D3-评测体系/code/03_graders.py` |
| `M07/event_log_replay.py` | `deep-dives/D2-Harness工程/code/02_event_log_replay.py` |
| `M08/multi_agent_supervisor.py` | `deep-dives/D8-多智能体系统/code/01_patterns.py` |
| `M08/isolation.py` | `deep-dives/D8-多智能体系统/code/04_isolation.py` |
| `M09/sandbox.py` | `deep-dives/D2-Harness工程/code/03_policy_pipeline.py`（权限-审批-沙箱管道层） |

> 深潜共 11 个分支 70 个实验（清单见各分支 `deep-dives/D*/code/README.md`），全部纯标准库、带 assert 自测、可独立运行；均已实跑通过（核对日期 2026-12-19）。

每个已实现实验都可用 `python code/<Mxx>/<file>.py` 直接跑（纯标准库，带 assert 自测）。

## 每个实验的写法约定

```python
"""
M0X / NN — 实验名
验证：这张卡想验证的那一个结论
跑法：python code/M0X/nn_xxx.py
依赖：只允许 openai / anthropic / pydantic / httpx 等基础库
"""
```

**统一要求**：

1. 文件顶部写清"验证什么"，跑完能直接看到结论。
2. 用 `assert` 或打印表格做自测，不要只 print。
3. 密钥从环境变量读，绝不硬编码。
4. 每个文件控制在 150 行以内 —— 超了说明该拆。

## 环境准备

```bash
python -m venv .venv && source .venv/bin/activate
pip install openai anthropic pydantic httpx rich
export OPENAI_API_KEY=...
export ANTHROPIC_API_KEY=...
```

## 完成打卡

- [ ] M01 · 五种 workflow 模式各跑通一个
- [ ] M02 · 手写 ReAct + 死循环防护（**最高优先级**）
- [ ] M03 · 真实 MCP Server 能被 client 连上
- [ ] M04 · 压缩器自测"关键约束不丢"
- [ ] M05 · 记忆写入/召回策略可演示
- [ ] M06 · 混合检索 + Rerank 跑通
- [ ] M07 · 自己的 mini harness（事件溯源 + 回放）
- [ ] M08 · LangGraph 断点恢复
- [ ] M09 · 评测集 + trace + 注入防御 + 预算护栏
