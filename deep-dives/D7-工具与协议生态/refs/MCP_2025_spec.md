# MCP_2025_spec

> 类型：协议规范（一手）
> 一手出处：Model Context Protocol 官方规范（modelcontextprotocol.io/specification；仓库 README 按 2025-06-18 版本与 2026 新特性讨论）
> 对应卡片：[[01-三种原语-tools-resources-prompts]]]]、[[02-传输方式-stdio-SSE-StreamableHTTP]]]]、[[03-写一个MCP-Server]]]]、[[08-2026规范新特性-无状态核心Tasks-MCPApps]]]]；分级：P0
> 精读日期：2026-12-19

## 一句话结论
MCP 是建立在 JSON-RPC 2.0 上的**能力供给协议**：服务端向客户端暴露三种原语（工具、资源、提示模板），通过能力协商握手决定彼此能用什么。

## 核心机制
- **JSON-RPC 2.0 消息**：request（带 id）/ response / notification；错误码遵循 JSON-RPC 约定（方法不存在 -32601、参数错 -32602 等）。
- **生命周期**：`initialize` 协商 protocolVersion 与 capabilities（tools/resources/prompts/logging…）→ 客户端发 `notifications/initialized` → 正常请求；关闭时优雅结束。
- **原语**：`tools/list` + `tools/call`（模型可调用的动作，返回 content[] 与 isError）；`resources/list` + `resources/read`（可按 URI 读取的数据）；`prompts/list` + `prompts/get`（用户可选的模板）。
- **传输**：stdio（本地子进程，逐行 JSON）与 Streamable HTTP（远程，可流式）；SSE 是早期 HTTP 传输形态。
- **能力/授权**：授权基于 OAuth 2.1 对齐，资源服务通过 Bearer token 校验；工具调用方的权限应由服务端独立校验，不能信任客户端声明。
- 2026 规范中"无状态核心 / Tasks / MCP Apps"等变化（具体条款：**待核实**，以官方变更日志为准）。

## 数据与实验
- 规范为协议文本，不含实验数据；生态热度/采用情况见本仓 industry 第 13 赛道（标注数据日期口径）。

## 可迁移到工程的结论
- 自己实现最小 Server/Client 时按"方法分派表 + 能力协商 + 错误分级"组织代码：见 `code/03_mcp_server.py`（2 tools + 1 resource + 1 prompt，含 stdio 服务循环）与 `code/04_mcp_client.py`（子进程真实往返、按 id 配对、错误分级）。
- 工具级错误用 `isError` 结果返回让模型能自纠；协议级错误用 JSON-RPC error（客户端异常）——两者语义别混。
- 远程 MCP 的安全边界与本地不同：必须做鉴权、按调用方校验权限、审计每次 tools/call。

## 局限与反驳
- 规范迭代快（版本间有 breaking/语义变化），按旧教程写死字段容易踩坑；客户端需容忍未知字段与版本协商失败。
- MCP 只规定"怎么描述与调用"，**不解决**工具合理设计与权限治理（见 D7·02、D7·05、D6·03）。
