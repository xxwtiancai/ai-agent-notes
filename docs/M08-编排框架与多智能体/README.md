# M08 · 编排框架与多智能体（Day 6 上午）

> **模块一句话**：先问"该不该用多 Agent"，再问"用哪个框架"。
> 多 Agent 的本质是**分布式协调问题**（任务分解、角色分配、状态管理、冲突处理），不是"多几个模型更聪明"。

- **深度**：★★
- **前置**：[[M02-Agent-Loop与经典范式]]、[[M07-Harness运行时工程]]
- **后续**：[[M09-评测可观测安全与成本]]

---

## 模块目标

1. 掌握框架选型方法论：确定性 vs 灵活性 → 生态 → 多 Agent 复杂度。
2. 掌握 LangGraph 核心：状态图、节点与边、checkpoint、interrupt（HITL）。
3. 了解主流框架定位（LangGraph / CrewAI / AutoGen-MAF / OpenAI Agents SDK / Claude Agent SDK / Google ADK / LlamaIndex / Pydantic AI）。
4. 掌握多 Agent 模式与通信设计，说清何时不该用多 Agent。
5. 掌握上下文 / 权限 / 存储三层隔离。

## 核心框架

**选型三步**：

```
1. 需要确定性还是灵活性？  → 图状态机（LangGraph） vs 角色委托（CrewAI）
2. 在哪个生态？            → OpenAI / Anthropic / Google / 微软 / 通用
3. 多 Agent 复杂度多高？   → 单 Agent 优先，多 Agent 按需
```

**核心原则**：框架选错通常不死人，**可观测性从第一天就开才是关键**。精通 1–2 个，了解多个。

**框架定位速查**：

| 框架 | 定位 | 强项 | 适合 |
|---|---|---|---|
| **LangGraph 1.0** | 生产级图编排 | 显式状态图、durable checkpoint、原生 HITL | 复杂有状态流程、合规行业 |
| **CrewAI** | 角色制多 Agent | 上手最快、角色直觉 | 1–2 天验证想法、内容流水线 |
| **AutoGen / MAF** | 对话式协作 | Handoff、多轮辩论 | 微软栈、研究型迭代 |
| **OpenAI Agents SDK** | 轻量交接 | 抽象少、handoff、guardrails | 已在 OpenAI 生态 |
| **Claude Agent SDK** | 编码 / 计算机使用 | 长程任务、subagents | 代码 Agent |
| **Google ADK 2.0** | Gemini/GCP | 图工作流、原生 A2A | 已在 GCP |
| **LlamaIndex Workflows** | 文档密集 | 检索集成最深 | 私域检索型 Agent |
| **Pydantic AI** | 类型安全 | 强类型输出、校验 | 强 schema 约束 |

**多 Agent 五种模式**：

```
1. Supervisor（中心化）   主 Agent 分派 → 子 Agent 执行 → 主 Agent 回收
2. Hierarchical（分层）   主 → 组长 → 组员，适合大型任务树
3. Router（路由）         按意图分派给专责 Agent
4. Debate（辩论）         多 Agent 独立给结论 → 交叉验证 → 收敛
5. Pipeline（流水线）     固定顺序传递，适合流程稳定场景
```

**何时不该用多 Agent**（面试加分项）：
- 任务不可并行拆分 → 单 Agent + 好工具更划算
- 子任务需要共享大量上下文 → 通信成本 > 收益
- 只是想"看起来更高级" → 复杂度与调试成本会反噬

## 子卡片清单

- [x] `01-框架选型方法论.md` ★★
- [x] `02-LangGraph核心-状态图节点边checkpoint.md` ★★★
- [x] `03-LangGraph的HITL与interrupt机制.md` ★★
- [x] `04-主流框架定位速查与最小示例.md` ◆
- [x] `05-何时不该用多Agent.md` ★★
- [x] `06-多Agent五种模式与选型.md` ★★★
- [x] `07-子Agent通信-消息协议任务分派结果回收.md` ★★★
- [x] `08-上下文权限存储三层隔离.md` ★★★
- [x] `09-中心化vs去中心化调度.md` ◆
- [x] `10-多Agent收益如何证明与评估.md` ◆
- [x] `11-低代码平台Coze-Dify-n8n的定位与迁移时机.md` ○

## 必答问题

1. 多 Agent 协作模式如何理解？多 Agent 相比单智能体的优势是什么？（阿里 / 美团）
2. 常见 Agent 架构模式有哪些？多 Agent 场景如何选型？（阿里）
3. 子 Agent 之间如何交互 / 通信？交互协议如何设计？串行还是并行，如何取舍？（美团 / 快手）
4. 主 Agent 如何动态识别并选择要调用的子 Agent？固定工作流还是动态判断？（美团）
5. 多个 Agent 策略结论 / 角色不一致时如何处理？（京东）
6. 主 Agent 怎么知道子 Agent 已经执行完成？子任务结果如何回收？（蔚来）
7. 多 Agent 用独立 JSON 消息做异步通信要怎么设计？通信失败有哪些兜底机制？（蔚来）
8. 用 Markdown 文件在 Agent 之间传递任务时，如何防止任务拆分阶段的错误一路传播？（字节）
9. 多个 Agent 如何做到完全隔离（上下文、权限、存储）？跨 Agent 统一存储怎么通信和传输？（字节 / 蚂蚁）
10. 多 Agent 调研类系统该选中心化还是去中心化调度？怎么做到子任务失败可回退、进度可观测？
11. 除了路由分发，还有哪些常见的多 Agent 协作方式？Agent Team 和动态任务分发机制了解吗？（字节）
12. 多智能体是否真的能提升效率？相比单智能体的独特价值怎么证明、怎么评估？（字节）
13. 子 Agent 执行中发现需要额外的新任务，任务应该怎么流转和审批？（腾讯广告）
14. Agent 平台的多模块集成架构如何设计？（腾讯）
15. 多 Agent 场景下主 Agent 和子 Agent 该用一样大小的模型吗？（阿里 / 滴滴）
16. 复杂场景既需要 Plan-Execute 全局规划、又需要 ReAct 实时反馈，架构上怎么兼顾？

## 验收标准

- [ ] `code/M08/langgraph_state.py`：一个带 checkpoint + interrupt 的状态图，重启后能从断点恢复。
- [ ] 画出五种多 Agent 模式的通信图，标出失败回退路径。
- [ ] 能回答"该不该用多 Agent"，给出至少 3 条否定判据。
- [ ] 说清 LangGraph 的状态快照机制（thread_id + checkpointer + 时间点恢复）。

## 必读一手资料

1. **LangGraph 官方文档**（一手，比任何教程都准）
2. LangChain Academy《Introduction to LangGraph》（免费）
3. Anthropic《Effective harnesses for long-running agents》—— Planner/Build/QA 三 Agent 分离
4. **A2A 规范**（Google，2026-03 v1.0）

## 常见坑

- ⚠️ **为了多 Agent 而多 Agent**：单 Agent + 清晰工具往往更好。
- ⚠️ **忽略状态持久化**：进程重启就丢状态，等于没有生产化。
- ⚠️ **子 Agent 之间直接共享上下文**：上下文隔离是多 Agent 的核心价值之一，共享就退化成单 Agent 了。
- ⚠️ **没有失败回退设计**：子任务失败后主 Agent 不知道该重试、换路还是上报。

## 待补 TODO

- [ ] 补 A2A 的 Agent Card 与 JSON-RPC 交互细节
- [ ] 补各框架在 MCP / Skills 上的支持差异
