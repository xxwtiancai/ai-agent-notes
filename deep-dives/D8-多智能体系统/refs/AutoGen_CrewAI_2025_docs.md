# AutoGen_CrewAI_2025_docs

> 类型：开源框架官方文档（两篇合并阅读）
> 一手出处：Microsoft AutoGen 文档（microsoft.github.io/autogen）与 CrewAI 文档（docs.crewai.com），2025 版；分级：P0
> 对应卡片：[[01-五种模式-Supervisor-Hierarchical-Router-Debate-Pipeline]]]]、[[01-子Agent交互协议设计]]]]、[[02-为什么共享上下文会让多Agent退化成单Agent]]]]；分级：P0
> 精读日期：2026-12-19

## 一句话结论
两个框架代表两种多 Agent 世界观：**AutoGen = 可编程对话/事件驱动**（消息在 Agent 间传递、由谁发言可编程），**CrewAI = 角色/任务/流程编排**（Agent 是有 role/goal/backstory 的员工，Task 是有描述的活）。

## 核心机制
- **AutoGen**：Agent 类（AssistantAgent / UserProxy / 工具 Agent）通过消息对话协作；GroupChat 由 GroupChatManager 选择下一位发言者；新版（v0.4+）转向分层 actor/事件驱动运行时（Core/AgentChat/Extensions），支持分布式与可观测。
- **CrewAI**：Crew = agents + tasks + process（sequential / hierarchical）；hierarchical 模式由自动生成的 manager 协调；另有 Flows（事件驱动、更确定性的流程编排）用于需要精确控制的场景。
- **共同点**：都把"共享会话历史"当默认上下文 → 容易上下文膨胀与互相污染；都提供工具封装与记忆组件。
- **设计取舍**：对话式灵活但结果不稳定、难评测；流程式确定性强但灵活性低（与本仓 D8·01"何时不该用多 Agent"一致）。

## 数据与实验
- 官方文档以机制与示例为主；性能/成功率对比均为自述或社区演示（原文未给出可复现的成功率对比数字）。
- 可对照本仓 `deep-dives/D8-多智能体系统/code/06_benefit_eval.py`：多 Agent 只有在"复杂任务占比 × 失败代价"足够高时才划算。

## 可迁移到工程的结论
- 框架默认的"共享全部历史"是反模式：应做上下文隔离并只回收结论（D5·06、D8·04）。
- 如果流程是确定的（固定阶段/固定角色），直接用 Workflow 或 Pipeline，不要上多 Agent 对话（D8·01）。
- 选框架时看：上下文隔离能力、事件日志/可观测性、能否把状态持久化与恢复（D2·04）。

## 局限与反驳
- 两框架 API 变动频繁（AutoGen v0.4 大重构、CrewAI Flows 新增），教程代码易过时。
- 框架包装的"角色扮演"不等于变强：多数任务的收益来自任务分解与验证，而非多个模型互相聊天（见 D8·06 的成本核算）。
