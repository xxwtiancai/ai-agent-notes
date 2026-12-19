# A2A_2026_spec-v1

> 类型：协议规范（一手）
> 一手出处：Agent2Agent (A2A) 协议规范（Google 主导，2026-03 v1.0；仓库 README 标注了该版本）
> 对应卡片：[[01-A2A是什么与Agent-Card]]]]、[[02-A2A与MCP的关系]]]]、[[04-JSON-RPC交互细节]]]]、[[06-任务生命周期与结果回收]]]]；分级：P0
> 精读日期：2026-12-19（协议细节以官方规范文本为准，未逐条核对之处已标待核实）

## 一句话结论
A2A 解决**"Agent 之间怎么互相委托任务"**：先用 Agent Card 声明能力，再以任务（Task）为中心、用 JSON-RPC 风格消息推进状态机，产物通过 artifact 交付。

## 核心机制
- **Agent Card**：发布在约定路径（如 `/.well-known/agent-card.json`）的 JSON：name、description、url、version、capabilities（streaming/pushNotifications 等）、默认输入输出模态、skills（id/name/description/examples）。
- **任务为中心**：`message/send` 发送用户消息（role + parts[{kind, text/file/data}]），返回 Task 对象：id、status.state（submitted / working / input-required / completed / failed / canceled …）、artifacts、history。
- **多轮澄清**：服务端信息不足时进入 `input-required`，客户端带同一 taskId 继续发送消息；已完成任务重复发送 → 幂等返回。
- **流式与推送**：能力声明开启时支持流式更新（SSE/流）与推送通知回调（长任务完成回推）。
- **与 MCP 的关系**：MCP 是"Agent ↔ 工具/数据"的纵向供给协议；A2A 是"Agent ↔ Agent"的横向协作协议，二者互补而非替代。
- 规范版本与细节字段（如 parts 的 kind 枚举、错误码）在 2026 v1.0 有调整：**待核实**，实现时按规范文本核对。

## 数据与实验
- 规范为协议文本，无实验数据；本仓可运行最小实现：`deep-dives/D8-多智能体系统/code/…` 对应 `deep-dives/D7-工具与协议生态/code/08_a2a_demo.py`（Agent Card + 两轮澄清 + tasks/get + 幂等）。

## 可迁移到工程的结论
- 远端 Agent 协作的第一步是读 Agent Card 做能力匹配；卡片里的 skills 描述质量决定被正确委托的概率。
- 任务状态机要显式：`input-required` 是真实业务里最常见状态，别用"超时重试"糊弄。
- 每个任务必须有稳定 taskId，续谈、查询、取消都靠它；完成后再发要幂等。

## 局限与反驳
- 规范演进中（v1 前后字段有不兼容变更），跨厂商互操作仍处于早期；本仓 industry 第 13 赛道记录采用状态时的标注日期。
- A2A 不解决信任问题：远端 Agent 的产出需验签/审计/结果校验，权限边界仍要靠 D6 的机制层设计。
