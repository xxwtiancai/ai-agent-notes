# 编排框架选型-图式vs角色vs移交

> **一句话结论**：先问「**要不要持久状态/恢复**」——要 → 图式（LangGraph 系）；不要 → 再看「**团队语言与云生态**」——TS 选 Mastra、.NET 选 Microsoft Agent Framework、GCP 选 ADK、AWS 选 Strands、OpenAI 选 Agents SDK、Anthropic 选 Claude Agent SDK；**1 个 Agent + 几个工具时直接手写 Loop，不要框架**。

- **深度**：★
- **所属**：industry / 02-Agent 编排框架
- **依赖**：[[01-编排框架全景-公司与框架]]、[[01-主循环与终止]]
- **后续**：[[02-何时不该用多Agent-三条否定判据]]

---

## 0. 这个问题在问什么

「团队要上 Agent，编排框架选哪个？自研还是用框架？」—— 需要给出一条**从约束到候选再到验证**的推理链，而不是丢一个名字。面试官通常会追问：为什么不用最火的？换模型怎么办？成本怎么控？

## 1. 核心框架

```
选型漏斗

① 真的需要框架吗？  单 Agent + ≤5 工具 + 线性循环 → 手写 Loop（D2 · 01）
      │ 需要
② 要不要持久状态？  跨请求恢复 / 长任务 / 人工审批 / 时间旅行
      │ 是 → 图式：LangGraph、LlamaIndex Workflows、Mastra、deepagents
      │ 否 ↓
③ 团队语言与生态？  Python / TS / Java / .NET；OpenAI / Anthropic / Google / AWS / Azure
      ↓
④ 约束检查        许可证（open-core/商业平台）、依赖数量、可观测（OTel）、MCP 支持
      ↓
⑤ 两周 POC        用同一任务集对比：完成率、步数、恢复能力、p95、单任务成本、迁移成本
```

**对比矩阵（按选型维度，不打总分）**

| 维度 | LangGraph | OpenAI Agents SDK | Claude Agent SDK | Google ADK | MS Agent Framework | CrewAI | Pydantic AI | Mastra |
|---|---|---|---|---|---|---|---|---|
| 控制流表达 | 图/状态机（最强） | 移交 + 少量编排 | Harness 内置循环 | 多 Agent/工作流 | 图（Workflows） | 角色任务 + Flows | 单 Agent + Graph | 工作流图 |
| 断点恢复 | 原生 checkpointer | Sessions（弱） | 依赖运行框架 | 有会话 | 有 | 有限 | 有限 | 有 |
| 语言 | Py/TS | Py/JS | Py/TS | Py/Java | Py/.NET | Py | Py | TS |
| 生态绑定 | 中立（LangChain） | OpenAI 最佳 | Anthropic 最佳 | GCP 最佳 | Azure/.NET 最佳 | 中立 | 中立 | TS 生态 |
| 多 Agent | 原生节点 | Handoffs | 子 Agent | 原生 | 原生 | 角色团队 | 有限 | 原生 |
| 许可风险 | MIT（平台商业） | MIT | MIT（模型商业） | Apache-2.0 | MIT | MIT（企业版商业） | MIT | open-core |
| 何时不用 | 简单单循环过重 | 需复杂恢复/分支 | 非 Claude 为主 | 非 GCP/Java | 非 .NET/Azure 且怕早期风险 | 成本/延迟敏感的确定性流程 | 复杂多 Agent | 非 TS 团队 |

## 2. 最小模板

```python
def choose_framework(*, language="python", persistent_state=False,
                     ecosystem="neutral", minimal=False):
    """返回首选框架 key。ecosystem: neutral|openai|anthropic|google|aws|microsoft|huggingface"""
    if language == "ts":
        return "mastra" if not persistent_state else "langgraph-js"
    if language == "java":
        return "google-adk-java"
    if language == "dotnet":
        return "ms-agent-framework"
    if minimal:
        return "smolagents" if ecosystem == "huggingface" else "openai-sdk"
    if persistent_state:
        return "langgraph"
    if ecosystem == "openai":
        return "openai-sdk"
    if ecosystem == "anthropic":
        return "claude-agent-sdk"
    if ecosystem == "google":
        return "google-adk"
    if ecosystem == "aws":
        return "strands"
    if ecosystem == "microsoft":
        return "ms-agent-framework"
    return "langgraph"          # 中立且需要长期可维护：从图式起步


def need_framework(*, agents: int, tools: int, needs_recovery: bool) -> bool:
    """单 Agent + 少量工具 + 无需恢复 → 不要框架，手写 Loop 更透明。"""
    return not (agents == 1 and tools <= 5 and not needs_recovery)


assert choose_framework(language="ts") == "mastra"
assert choose_framework(language="ts", persistent_state=True) == "langgraph-js"
assert choose_framework(language="java") == "google-adk-java"
assert choose_framework(persistent_state=True, ecosystem="openai") == "langgraph"
assert choose_framework(ecosystem="anthropic") == "claude-agent-sdk"
assert choose_framework(ecosystem="aws") == "strands"
assert choose_framework(minimal=True) == "openai-sdk"
assert choose_framework() == "langgraph"
assert need_framework(agents=1, tools=3, needs_recovery=False) is False
assert need_framework(agents=2, tools=8, needs_recovery=True) is True
print("决策函数自测通过")
```

## 3. 变体与权衡

| 落地方案 | 组成 | 优点 | 代价 | 何时不用 |
|---|---|---|---|---|
| 手写 Loop | 自己的 ReAct 循环 + 工具注册表 | 完全透明、无依赖、易调试（D2 功底） | 恢复/并行/HITL 要自己做 | 任务简单但团队无底层经验 → 先用框架学 |
| 图式生产栈 | LangGraph + 自托管 checkpointer（Postgres/Redis）+ OTel | 可恢复、可审计、可测试、可换模型 | 学习成本、图设计易过度复杂 | 一次性脚本、原型 |
| 生态原生 | 对应云 SDK（ADK/Strands/Agents SDK/Claude SDK） | 省集成、平台能力（eval、托管、MCP）开箱 | 绑定强、换云迁移贵 | 多云/中立要求 |
| 角色团队 | CrewAI / MAF | 快做角色协作原型 | 成本高、可控性弱 | 有严格延迟/成本预算 |

## 4. 坑与边界

- **框架 ≠ 平台**：LangGraph 的持久化需要自己配 checkpointer 存储；平台版是另一套商业产品；Claude Agent SDK 自带工具用 Claude API 最顺。
- **版本与状态**：选前看 `archived` 与 `pushed_at`；AutoGen 已归档并入 Microsoft Agent Framework，不要照旧教程起新项目。
- **多 Agent 不是默认项**：先证明单 Agent 不够（D8 三条否定判据），否则只是把成本与失败率放大。
- **锁定成本**：检查「状态是否可导出、追踪是否走 OTel、模型调用是否走统一接口、工具是否走 MCP」。没有这四样，迁移至少 1–2 个迭代。
- **许可证**：Mastra 的 `ee/`、LangGraph Platform、Claude API 都是商业条款；MIT 的 SDK 不等于整条链路免费。
- **POC 指标**：同一 20 条任务，记录完成率、平均/最大步数、失败可恢复率、p95 延迟、单任务成本、代码行数与依赖数。

## 5. 面试问答

**Q1：你们为什么选 LangGraph 而不是 OpenAI Agents SDK？**
A：核心区别是控制流表达与恢复。我们的任务是长流程 + 人工审批 + 断点恢复，LangGraph 的图与 checkpointer 是原生能力；Agents SDK 的 handoff 更轻，但复杂状态要自己拼。代价是学习曲线与概念数量，我们用模板和限制节点类型来控制。
- 追问：如果只用 OpenAI 模型，会换吗？→ 不会仅因模型就换编排层；模型通过统一接口接入，编排层要承载状态和审计，换模型比换编排成本低。

**Q2：什么时候不该用框架？**
A：单 Agent、≤5 个工具、线性循环、无跨请求恢复时，手写 Loop 更透明，出问题能定位到提示词、工具还是上下文（D2 的 200 行内实现）。框架的价值在状态、审批、并行和生态，不在「帮你调 API」。
- 追问：手写 Loop 怎么不重造轮子？→ 只写控制流，工具协议用 MCP/SDK、追踪用 OTel，把精力留给评测与恢复。

**Q3：怎么防止被单一框架锁死？**
A：三层隔离：模型调用层用统一 provider（如 LiteLLM 或自写）；工具层用 MCP 或 JSON Schema 注册表；追踪用 OpenTelemetry。状态层尽量用通用结构（消息 + 检查点）并保留导出。这样换框架主要是重写编排代码。
- 追问：迁移时最痛的是什么？→ 框架特有的状态格式、重试语义和内建工具依赖，不是模型调用。

## 6. 关联卡片

- 原理：[[01-主循环与终止]]、[[02-工具系统与策略管道]]、[[01-五种模式-Supervisor-Hierarchical-Router-Debate-Pipeline]]、[[02-何时不该用多Agent-三条否定判据]]
- 同层：[[01-编排框架全景-公司与框架]]、[[02-工作流平台选型-Agent与编排]]
- 落地：[[02-工具Schema设计-ACI即提示词]]

## 待补 TODO

- [ ] 补同一任务在各框架下的最小实现与步数/成本对比
- [ ] 补 Microsoft Agent Framework 与 AutoGen/SK 的迁移路径（待官方稳定）
- [ ] 补 LangGraph checkpointer 自托管选型（Postgres vs Redis vs 自研）
