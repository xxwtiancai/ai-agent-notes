# 工作流平台选型-Agent与编排

> **一句话结论**：先问**谁来改流程**和**任务会不会长跑**：业务/内部工具 → 低代码（Dify、n8n、Langflow，注意许可）；工程师 + 长任务/要恢复 → **Temporal**（MIT，持久执行）或 **Trigger.dev**（Apache-2.0）；事件驱动可看 Inngest（SSPL 需评估）；**核心 Agent 链路仍建议代码框架 + 持久执行 + 观测**，低代码只做外壳与内部工具。

- **深度**：★
- **所属**：industry / 14-工作流与 Agent 平台
- **依赖**：[[01-工作流平台全景-低代码与持久执行]]、[[01-五种模式-Supervisor-Hierarchical-Router-Debate-Pipeline]]
- **后续**：[[02-编排框架选型-图式vs角色vs移交]]

---

## 0. 这个问题在问什么

「我们想做一套 Agent 工作流，用 Dify/n8n 还是自己写？任务要跑十几分钟怎么办？审批怎么加？」—— 面试官要听：你是否把**低代码 vs 代码优先**、**编排 vs 持久执行**分清，并能给出并存的架构与验收方法。

## 1. 核心框架

```
选型两台过滤器

  过滤器 1：流程由谁维护？
  业务/运营要自己能改 → 低代码平台（限制核心化）
  工程师版本化/测试/Review → 代码框架 + 持久执行

  过滤器 2：任务生命周期？
  秒级同步 → 普通 API + 队列即可
  分钟级以上 / 等人工 / 跨系统补偿 → 持久执行（Temporal / Trigger.dev / Inngest）

  生产推荐三层：
  交互层（低代码/内部工具，可选） → 编排层（LangGraph/Agents SDK） → 持久执行（Temporal）
```

**平台选型矩阵**

| 需求 | 首选 | 备选 | 注意 |
|---|---|---|---|
| 内部 RAG/客服 Agent 快速上线 | Dify | Langflow、Coze Studio | Dify 修改版 Apache；Coze 活跃度 |
| 业务自己改自动化流程 | n8n | Activepieces | n8n fair-code 非 OSI；不能做竞争托管 |
| 必须 MIT/宽松许可 + 可视化 | Langflow | 自研前端 | 生产治理能力需自补 |
| Python 团队、要代码可控 | LangGraph 等代码框架（见 02 赛道） | Prefect（数据类） | 不把核心逻辑放画布 |
| 长时任务/人工审批/补偿 | Temporal | Trigger.dev | 运维与学习成本 |
| TS 团队、后台任务/Agent 长流程 | Trigger.dev | Temporal | 自托管复杂度评估 |
| 事件驱动 + 步骤函数 | Inngest（SSPL 评估） | Trigger.dev | SSPL 非 OSI |
| 数据/批处理 ETL | Airflow / Prefect / Kestra | — | 不是实时 Agent 运行时 |

## 2. 最小模板

```python
def choose_workflow_stack(*, builder: str = "engineer", long_running: bool = False,
                          durable_needed: bool = False, event_driven: bool = False,
                          license_strict: bool = True) -> str:
    """
    builder: business | mixed | engineer
    """
    if durable_needed or long_running:
        if license_strict:
            if event_driven:
                return "trigger.dev（Apache-2.0，事件/后台任务）；需要强持久语义选 temporal"
            return "temporal（MIT，持久执行/补偿/审批）或 trigger.dev（Apache-2.0）"
        return "temporal / trigger.dev / inngest（SSPL，需法务评估）"
    if builder == "business":
        return "dify（一体化，modified Apache）或 n8n（fair-code，注意许可）；先小范围验证"
    if builder == "mixed":
        if license_strict:
            return "langflow（MIT）或 coze-studio（Apache-2.0，需观察活跃度）"
        return "dify / n8n / activepieces（逐条核对许可与 open-core 目录）"
    return "代码框架（LangGraph / OpenAI Agents SDK，见 02 赛道）+ 任务队列；低代码只做外围工具"


assert choose_workflow_stack(builder="business").startswith("dify")
assert choose_workflow_stack(builder="mixed", license_strict=True).startswith("langflow")
assert choose_workflow_stack(builder="engineer").startswith("代码框架")
assert choose_workflow_stack(long_running=True).startswith("temporal")
assert choose_workflow_stack(event_driven=True, durable_needed=True).startswith("trigger.dev")
assert "inngest" in choose_workflow_stack(durable_needed=True, license_strict=False)
print(choose_workflow_stack(long_running=True, license_strict=True))
```

## 3. 变体与权衡

| 组合方案 | 适用 | 优点 | 代价 | 何时不用 |
|---|---|---|---|---|
| 纯低代码 | 内部工具、POC、运营自动化 | 最快、非工程可维护 | 复杂逻辑/测试/锁定/许可 | 核心业务、多团队协作 |
| 代码框架 + 低代码外围 | 产品团队 | 核心可控、外围灵活 | 两套体系、要治理 | 小团队无低代码需求 |
| 代码框架 + Temporal | 长流程生产 Agent | 可靠、可恢复、可审计 | 服务端运维与学习成本 | 秒级短任务 |
| 纯数据编排 | 批处理 ETL/数据管道 | 调度成熟 | 不适合实时交互 | Agent 在线对话 |
| 事件驱动（Trigger.dev/Inngest） | 异步任务、Webhook 触发 | 开发体验好、可重放 | 许可/平台依赖 | 强持久事务/复杂补偿 |

**POC 验收（两周）**

1. 杀进程恢复：任务跑到一半杀掉 worker，重启后能否从检查点继续且不重复扣费/下单。
2. 审批流：等待人工 24h 后继续；超时/取消/拒绝路径都正确。
3. 幂等：同一事件重复投递不产生双写。
4. 观测：每步耗时/失败/重试可查；能追到具体模型/工具调用。
5. 许可与导出：流程定义可否导出/版本化；LICENSE 条款是否满足商用。

## 4. 坑与边界

- **把核心逻辑放进画布**：版本管理、Code Review、单测、灰度都难；半年后无法维护。
- **许可**：n8n fair-code（非 OSI）、Inngest SSPL、Dify 修改版 Apache、Flowise 已归档、Coze 更新趋缓——选型前查。
- **长任务不持久**：HTTP 请求超时/worker 重启会丢状态；必须用持久执行或自建检查点。
- **重试不幂等**：重复发邮件/扣款/下单；Activity 必须幂等或去重键。
- **安全**：Webhook 验签、凭据 vault、第三方模板/插件供应链、多租户隔离。
- **观测缺口**：平台日志不足以定位模型/工具级问题；接 OTel 与评测回流（见 04 赛道）。

## 5. 面试问答

**Q1：Dify 能不能作为公司 Agent 的主平台？**
A：取决于场景：内部知识助手/运营工具可以，快且够用；面向客户的核心 Agent 建议代码框架 + 自建状态机/持久执行，因为要测试、灰度、多租户、成本控制与故障恢复。即便用 Dify，也要把 prompt/工具定义放代码仓库。
- 追问：如何防止被 Dify 锁定？→ 流程与 prompt 可导出、模型走 OpenAI 兼容网关、工具走 MCP/HTTP，核心数据留自己库。

**Q2：Temporal 和消息队列（Kafka/RabbitMQ）怎么选？**
A：消息队列负责异步解耦与削峰；Temporal 负责有状态的长流程编排（重试、超时、补偿、定时器、人工信号）。复杂订单/Agent 审批流用 Temporal，单纯异步事件用队列；也可以队列触发 Temporal 工作流。
- 追问：Temporal 的代价？→ 服务端（Cassandra/Postgres 等）运维、确定性工作流代码约束、版本兼容要设计。

**Q3：业务要求「自己拖拽改流程」，工程要求可测试，怎么办？**
A：分层：业务可改的部分用低代码平台（限字段/模板级配置）并提供审批与回滚；核心 Agent 状态机留在代码里，低代码只调用受控 API/MCP 工具。不要为了业务自助而把核心逻辑整体交给画布。

## 6. 关联卡片

- 原理：[[01-主循环与终止]]、[[02-何时不该用多Agent-三条否定判据]]、[[06-通信失败的兜底机制]]（D8）
- 同层：[[01-工作流平台全景-低代码与持久执行]]、[[02-编排框架选型-图式vs角色vs移交]]、[[02-可观测选型-OpenTelemetry为轴]]
- 落地：[[01-回归门禁设计]]（D3）

## 待补 TODO

- [ ] 补 Temporal + LLM Agent 的最小可运行示例（Activity/Retry/Signal）
- [ ] 补 Dify/n8n/Langflow 许可条款核对与商用限制摘要
- [ ] 补「杀进程恢复 + 审批等待」的 POC 脚本
