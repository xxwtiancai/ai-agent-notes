# 02-Agent 编排框架

> **定位**：LangGraph、OpenAI Agents SDK、Claude Agent SDK、Google ADK、Microsoft Agent Framework、CrewAI、Pydantic AI、Mastra、Agno、LlamaIndex、Strands…谁是谁、各自站在哪个生态、什么场景选哪个。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-编排框架全景-公司与框架.md` ◆
- [x] `02-编排框架选型-图式vs角色vs移交.md` ★

## 一句话结论

编排框架按编程模型分四派：**图/状态机**（LangGraph、LlamaIndex Workflows、Mastra）、**轻量移交**（OpenAI Agents SDK、Claude Agent SDK、Google ADK、Strands、smolagents）、**角色/团队**（CrewAI、Microsoft Agent Framework、Agno）、**成品 Agent 应用**（OpenHands）。**生产看状态与可恢复，选型看团队语言与云生态。**

## 本赛道要能回答的三问

1. 主流的编排框架都有谁、归属哪家公司/组织、许可证与维护状态如何（AutoGen 已归档并入 Agent Framework；Swarm 已归档并入 Agents SDK）。
2. 各框架相对优势：LangGraph 的持久状态图、OpenAI Agents SDK 的轻量移交与 tracing、Claude Agent SDK 的 harness 能力、ADK 的 Google 生态、CrewAI 的角色协作。
3. 怎么选：先问「要不要持久状态图 / 团队语言 / 云生态绑定 / 要不要最小依赖」，再看是否根本不该用框架（简单场景直接手写 Loop，见 D2）。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 代码可独立运行（含 assert）
- [ ] 框架状态/许可证标注「截至 2026-12-18（GitHub API）」

## 关联

- 原理卡：D2 [[01-主循环与终止]]、D8 [[01-五种模式-Supervisor-Hierarchical-Router-Debate-Pipeline]]、[[02-何时不该用多Agent-三条否定判据]]
- 落地：[[05-三套编码Harness对照-见D2-08]]、[[01-编码Agent的难点-长任务一致性]]
