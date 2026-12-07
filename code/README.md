# code · 最小可运行模板代码

> **原则**：每个实验都必须能独立跑起来，且**不 import 任何 agent 框架**（Day 2 之前）。
> 宁短勿全 —— 模板代码的目的是"能改坏、能验证、能带走"，不是"功能完整"。

## 目录规划

```
code/
├── M01/                     # 认知：augmented LLM / 五种 workflow 模式
│   ├── augmented_llm.py
│   ├── workflow_chaining.py
│   ├── workflow_routing.py
│   ├── workflow_parallel.py
│   ├── workflow_orchestrator.py
│   └── workflow_evaluator.py
├── M02/                     # 内核：手写 Loop（★ 最重要）
│   ├── react_agent.py            # 不依赖框架的 ReAct
│   ├── plan_execute.py
│   ├── reflection.py
│   └── loop_guard.py             # 死循环三层防护
├── M03/                     # 工具与协议
│   ├── function_calling.py
│   ├── tool_robustness.py        # 校验/重试/超时/幂等
│   ├── tool_output_trim.py       # 大结果裁剪与落盘
│   ├── mcp_server.py             # 一个真实 MCP Server
│   └── skills_progressive.py     # 渐进式披露
├── M04/                     # 上下文工程
│   ├── context_budget.py         # 上下文预算表
│   ├── compaction.py             # 带不可压缩清单的压缩器
│   ├── notes_externalize.py      # 结构化笔记
│   └── big_result_offload.py
├── M05/                     # 记忆与状态
│   ├── memory_layers.py
│   ├── write_policy.py           # 写入判据
│   ├── recall_policy.py          # 召回 + 阈值 + 防污染
│   └── checkpoint_resume.py
├── M06/                     # RAG
│   ├── hybrid_search.py          # BM25 + 向量
│   ├── rerank.py
│   └── rag_eval.py               # 召回@K / Faithfulness
├── M07/                     # Harness（复用 ../deepseek-harness 等源码）
│   ├── mini_harness.py           # 自己实现一个最小 harness
│   └── event_log_replay.py       # 事件溯源与回放
├── M08/                     # 编排
│   ├── langgraph_state.py        # checkpoint + interrupt
│   ├── multi_agent_supervisor.py
│   └── isolation.py              # 上下文/权限/存储三层隔离
├── M09/                     # 评测 / 可观测 / 安全 / 成本
│   ├── eval_harness.py           # 三层指标 + 评测集
│   ├── llm_judge.py
│   ├── tracing.py                # trace / span / 成本归因
│   ├── injection_defense.py      # 直接 + 间接注入
│   ├── sandbox.py
│   └── budget_guard.py           # 预算护栏 + 模型路由
└── tracks/                  # 纵轴：四条主线的可运行实现 ★
    ├── T1_memory/                # 分层记忆：写入 / 召回 / 治理 / 评测
    │   ├── layers.py
    │   ├── write_policy.py
    │   ├── recall_policy.py
    │   └── memory_eval.py        # 消融实验
    ├── T2_runtime/               # 自己的 mini runtime
    │   ├── state_machine.py
    │   ├── event_log.py          # 事件溯源 + replay
    │   ├── policy_pipeline.py    # 校验/权限/审批/沙箱/裁剪/审计
    │   ├── context_scheduler.py
    │   ├── budget_guard.py
    │   └── mini_runtime.py       # 集大成
    ├── T3_eval/                  # 评测体系
    │   ├── dataset.py            # 20 条评测集
    │   ├── graders.py            # 代码评分器 + LLM-judge
    │   ├── metrics.py            # 三层指标
    │   ├── error_analysis.py     # 轨迹归类找失败簇
    │   └── regression_gate.py
    └── T4_observability/         # 可观测
        ├── tracing.py            # event / span / trace
        ├── cost_attribution.py
        ├── failure_taxonomy.py
        └── alert.py
```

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

**横轴（模块）**
- [ ] M01 · 五种 workflow 模式各跑通一个
- [ ] M02 · 手写 ReAct + 死循环防护（**最高优先级**）
- [ ] M03 · 真实 MCP Server 能被 client 连上
- [ ] M04 · 压缩器自测"关键约束不丢"
- [ ] M05 · 记忆写入/召回策略可演示
- [ ] M06 · 混合检索 + Rerank 跑通
- [ ] M07 · 三大 Harness 六子系统对照
- [ ] M08 · LangGraph 断点恢复
- [ ] M09 · 评测集 + trace + 注入防御 + 预算护栏

**纵轴（主线）★ 更重要**
- [ ] T1 · 分层记忆可运行 + **一次记忆消融实验**
- [ ] T2 · **自己的 mini runtime**（事件日志 + 回放 + 预算 + 策略管道 + compaction）
- [ ] T3 · 20 条评测集 + 两种评分器 + **一次完整错误分析报告**
- [ ] T4 · tracing 三层 + 成本归因 + **用 trace 定位一个真实 bug**
