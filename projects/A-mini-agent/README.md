# 项目 A · mini-agent 框架

> 对应总览：[../README.md](../README.md) ｜ 目录约定：`projects/A-mini-agent/`
> 目标：**不依赖任何 Agent 框架**，从零实现一个可安装、可评测、可回放的最小 Agent 框架，证明"原理我亲手写过"。

## 1. 目标与非目标

**必须有（验收范围）**
- Agent Loop：`observe → think → act → observe`，支持最大步数 / 预算 / 无工具调用三类终止条件。
- 工具层：函数签名 → JSON Schema 自动生成；参数校验与失败回传；未知工具不崩溃。
- 安全与护栏：死循环三层防护（轮次上限 / 重复签名检测 / token 预算）；高危动作可选审批门。
- 上下文管理：固定拼装顺序 + 压缩（含不可压缩清单）+ 大工具结果外置成引用。
- 状态与回放：append-only 事件日志，可从任意事件重放出状态；故障后可恢复。
- 评测：20 条用例的评测集 + 三层指标（结果 / 过程 / 成本）+ 回归门禁脚本。
- 5 个示例：天气查询 / 文件操作 / 代码执行（沙箱）/ 检索问答 / 多工具组合。

**明确不做（避免范围膨胀）**
- 不自建向量数据库、不自研模型推理、不做多 Agent 协作与图形界面。
- 不追求与 LangChain 等生态兼容；只暴露清晰的 `Tool` / `LLM` 两个协议接口。

## 2. 里程碑（建议 5 个半天）

| 阶段 | 交付物 | 验收方式 | 参考本仓 |
|---|---|---|---|
| M1 骨架 | `loop.py` + `Tool` 注册 + 假 LLM（FakeLLM） | 一条 `python -m miniagent.run examples/hello.py` 能跑完全程并打印事件日志 | D2 `code/01_mini_harness.py`、D7 `07_robustness.py` |
| M2 安全 | 循环守卫 + 预算护栏 + 权限判定层 | 构造重复调用/超预算用例，断言被拦且 `executor` 只执行一次 | D2 `05_loop_guard.py`、D9 `05_budget_guard.py`、D6 `04_permission_model.py` |
| M3 上下文 | 拼装顺序 + 压缩 + 笔记外化 | 长对话 20 轮后上下文仍 ≤ 预算，且硬约束字符串仍在 | D5 `01_context_budget.py`、`02_compression.py`、`04_notes_externalize.py` |
| M4 状态 | 事件日志 + replay + 断点恢复 | `rebuild(log) == live`；重启后能从检查点继续 | D2 `02_event_log_replay.py`、D6 `05_hitl_gate.py` |
| M5 评测 | 20 条用例 + 门禁 + 真实 LLM 适配 | 改 prompt 前后跑评测，门禁能拦截回退 | D3 `01_dataset.py`→`06_regression_gate.py`、D7 `01_function_calling.py` |

## 3. 目录与接口约定

```
A-mini-agent/
├── README.md            # 30 秒说清：做什么、怎么跑、数字如何
├── pyproject.toml       # pip install -e . 可装
├── src/miniagent/
│   ├── loop.py          # 主循环 + 终止条件
│   ├── tools.py         # Schema 生成 + 校验 + 执行
│   ├── context.py       # 拼装 / 压缩 / 不可压缩清单
│   ├── memory.py        # 笔记外化 + 长期记忆最小实现（可选）
│   ├── guard.py         # 循环守卫 + 预算护栏
│   ├── events.py        # 事件日志 + replay
│   └── llm.py           # LLM 协议 + FakeLLM + OpenAI/Anthropic 适配（env 读 key）
├── examples/            # hello / weather / files / sandbox / rag
└── eval/                # cases.jsonl + runner.py + gate.py（可复现脚本）
```

**接口硬约束**：`Tool` 只有 `name / description / schema() / run(args)` 四个面；`LLM` 只有 `complete(messages, tools) -> Call/Text`；所有随机性/时间从参数注入（保证评测可复现）。

## 4. 验收清单（写完逐项勾）

- [ ] `pip install -e .` 后，一条命令跑通 5 个示例（无 API key 时用 FakeLLM，有 key 时切真实模型）
- [ ] 三个终止条件各有一个单测/演示；死循环样例必须被拦并输出原因
- [ ] 工具名不存在、参数缺字段、参数类型错：都返回"可行动错误"，不抛未捕获异常
- [ ] 20 条评测用例给出：成功率、平均步数、重复调用率、p95 耗时、每成功任务成本（脚本可重跑）
- [ ] 至少 3 条失败用例被写进 README 的"失败分析"（为什么错、怎么改）
- [ ] 事件日志可重放：`python -m miniagent.replay <trace.jsonl>` 得到与线上一致的终态
- [ ] README 30 秒能看懂 + 一张架构图 + 一组真实数字

## 5. 指标怎么测（口径先行，不编数字）

- 成功率 = 通过断言用例 / 总用例（断言写进 `eval/cases.jsonl`，不靠肉眼）。
- 重复调用率 = 同签名连续出现次数 / 总工具调用次数（用于验证循环守卫）。
- 成本 = 输入/输出/缓存 token × 当期官方单价（记住标模型名+日期）；**同时报告每成功任务成本**。
- 所有数字更新在 README 顶部「结果」表，并注明运行日期、模型版本、评测集版本。

## 6. 常见坑（提前写在 README）

- 把"模型不调工具了"当作唯一终止条件 → 模型重复输出同一工具调用会死循环（必须有重复签名检测）。
- 把 history 直接 append 却从不裁剪 → 第 10 轮起成本爆炸（压缩必须给"不可压缩清单"）。
- 只做 print 不做 assert → 自己也不知道对不对；每条示例配一条断言。
- 在评测里直接用模型自评代替断言 → 分数不可比（judge 需要校准，见 D3）。

## 7. 简历与面试速记

> "手写了一个零依赖 mini-agent 框架：循环/工具/上下文/事件日志/评测全链路自实现，20 条评测用例成功率 __%、p95 __ms、每成功任务成本 $__，能拦截重复调用与超预算；读了三大 Harness 源码来对齐设计。"

面试追问必答点：终止条件设计、循环守卫三档、压缩保约束、事件溯源为什么比快照更可靠（D2/D5 卡片）。
