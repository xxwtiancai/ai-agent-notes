# 13-MCP 与 Agent 互操作协议

> **定位**：工具/数据接入的事实标准 MCP 与 Agent 间协作协议 A2A：官方 SDK、官方 servers、FastMCP、Inspector、Registry、MCP 网关，以及 2026 规范方向（无状态核心、Tasks、MCP Apps）。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-MCP生态全景-官方实现与网关.md` ◆
- [x] `02-MCP与A2A选型-自建与托管.md` ★

## 一句话结论

写 MCP Server：Python 用 **FastMCP**（高层）或官方 `python-sdk`（低层）；TS/Go/C# 用官方 SDK；客户端用官方 SDK + **Inspector** 调试。多 Server 管理用 **MCP 网关**（`microsoft/mcp-gateway` 或自建，注意 `docker/mcp-gateway` 已归档）；跨组织 Agent 协作在 MCP 之外加 **A2A**（Linux 基金会）。**MCP 已捐赠给 Linux 基金会下的 AAIF**，不再是 Anthropic 单方项目。

## 本赛道要能回答的三问

1. 谁在做：Anthropic 发起、现由 Agentic AI Foundation（Linux 基金会，2025-12）托管 MCP；Google 发起并捐给 Linux 基金会的 A2A；Prefect（FastMCP）；Microsoft、Docker 的 MCP 网关；IBM/BeeAI 的 ACP（已归档）。
2. 各方案优势：FastMCP 的装饰器开发体验、官方 SDK 的协议一致性、Inspector 的调试能力、mcp-gateway 的聚合/鉴权、A2A 的跨组织 Agent Card 与任务协作。
3. 怎么选：自用本地工具还是远程多租户 → 是否需要鉴权（OAuth 2.1）→ 多 Server 是否要网关/Registry → 是否跨组织（A2A）→ 许可证与仓库状态。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 规范与项目状态截至 2026-12-18（规范细节以官方文档为准）

## 关联

- 原理卡：D7 [[01-A2A是什么与Agent-Card]]、[[05-MCP与FC的正交关系]]、[[07-MCP安全性设计]]、[[08-2026规范新特性-无状态核心Tasks-MCPApps]]
