# 14-工作流与 Agent 平台

> **定位**：可视化/低代码 Agent 与工作流平台（Dify、Coze Studio、n8n、Langflow、Flowise（已归档）、Activepieces）与持久执行工作流引擎（Temporal、Inngest、Trigger.dev、Prefect、Kestra、Airflow、Windmill、Dagu）的定位、许可与选型。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-工作流平台全景-低代码与持久执行.md` ◆
- [x] `02-工作流平台选型-Agent与编排.md` ★

## 一句话结论

**低代码平台适合内部自动化与快速验证**（Dify、Coze Studio、n8n、Langflow），**不适合承载长期演进的核心业务逻辑**；**长任务/需恢复的 Agent 流程要用持久执行引擎**（Temporal MIT 首选；Trigger.dev Apache-2.0 事件驱动；Inngest SSPL 注意许可）。**许可陷阱多**：n8n fair-code、Inngest SSPL、Dify 修改版 Apache、Activepieces/HiFlow 类 open-core。

## 本赛道要能回答的三问

1. 谁在做：LangGenius（Dify）、字节（Coze Studio）、n8n、DataStax（Langflow）、FlowiseAI（已归档）、Activepieces、Temporal Technologies、Inngest、Trigger.dev、Prefect、Kestra、Apache Airflow、Windmill、Dagu。
2. 各方案优势：Dify 的一体化（RAG+Agent+工作流）、n8n 的集成数量与自动化、Langflow 的 MIT 与 Python 生态、Temporal 的持久执行与补偿、Trigger.dev 的开发体验、Prefect/Airflow 的数据编排。
3. 怎么选：使用者是业务还是工程师 → 是否长任务/需断点恢复 → 是否必须 OSI 许可 → 是否要自托管 → 是否值得为低代码牺牲可测试性。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 状态/许可证截至 2026-12-18

## 关联

- 原理卡：D8 [[01-五种模式-Supervisor-Hierarchical-Router-Debate-Pipeline]]、[[04-中心化vs去中心化调度]]、D2 [[01-主循环与终止]]
