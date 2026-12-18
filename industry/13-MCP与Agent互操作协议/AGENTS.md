# 13-MCP 与 Agent 互操作协议 · 子域 AGENTS

> 遵循 `../AGENTS.md`；下面是本赛道**专有**约束。

## 硬约束

1. **协议事实以官方规范与日期为准**：MCP 版本、Tasks、MCP Apps、stateless 核心仍在演进；写到具体特性要标「截至 2026-12，以官方 spec 为准（待核实）」。
2. **治理归属**：MCP 于 2025-12 捐赠给 Agentic AI Foundation（Linux 基金会）；A2A 由 Google 发起并捐给 Linux 基金会（2025）；ACP 已归档（2025-08）；不要写成「Google 的 A2A 现在是 Google 私有」或「MCP 只归 Anthropic」。
3. **许可证**：MCP 官方仓库正从 MIT 过渡到 Apache-2.0（以各仓库 LICENSE 为准）；FastMCP 为 Apache-2.0；A2A 为 Apache-2.0；`docker/mcp-gateway` 已归档（2026-11），`microsoft/mcp-gateway` 为 MIT。
4. **安全红线**：写 MCP 安全只写机制与防线（工具投毒、混淆代理、OAuth token 透传、提示注入），**不写可用攻击 payload**，用 `[PAYLOAD_PLACEHOLDER]`。
5. **不把 MCP 当「万能插件」**：写清 MCP 与 Function Calling 的正交关系、与 Skills/A2A 的边界（回 D7）。
6. **代码**：决策函数覆盖「Server 语言选择 / 鉴权 / 多 Server 网关 / 跨组织 A2A」等输出。
