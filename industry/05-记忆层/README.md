# 05-记忆层

> **定位**：Agent 长期记忆这个赛道有哪些开源项目与公司产品（Mem0、Zep/Graphiti、Letta、Cognee、MemOS、LangMem…），各自解决记忆的哪一段，什么情况下**不该买/不该上库**。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-记忆层全景-公司产品与开源.md` ◆
- [x] `02-记忆层选型-自建还是托管.md` ★

## 一句话结论

记忆产品的差异在**抽取与写入策略、存储形态（向量/图/事件）、治理（冲突/过期/删除）与是否绑定运行时**。开源里 **Mem0**（通用抽取 API 最常见）、**Zep/Graphiti**（时序知识图谱）、**Letta**（自编辑记忆的 Agent 运行时）、**Cognee**（图+向量管线）、**MemOS**（记忆操作系统/研究向）；**多数团队的正确起点是自建「写入策略 + Postgres/pgvector + 评测」**，等有明确瓶颈再引入框架。

## 本赛道要能回答的三问

1. 谁在做：Mem0（Mem0.ai）、Zep（Zep AI，Graphiti）、Letta（MemGPT 血统）、Cognee、MemTensor（MemOS）、LangChain（LangMem）、Redis（Agent Memory Server）、Super Memory 等；大厂模型记忆功能（ChatGPT/Claude 记忆）是闭源产品参照。
2. 各方案优势：Mem0 的即插即用抽取、Graphiti 的时序有效性、Letta 的自编辑分层记忆、Cognee 的数据管线、LangMem 的 LangGraph 集成。
3. 怎么选：记忆类型（事实/偏好/ episodic/流程）→ 写入由谁决定 → 是否必须时序图谱 → 自托管/托管 → 治理与评测；以及**什么时候只用文件/SQL 就够**。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 项目状态/许可证截至 2026-12-18

## 关联

- 原理卡：D1 [[01-两套分类法-时间分层与认知类型]]、[[04-存储选型-向量结构化图谱事件日志]]、[[02-召回污染的成因与量化]]、[[04-记忆评测的陷阱]]、[[03-长期记忆vsRAG-区别与架构差异]]
