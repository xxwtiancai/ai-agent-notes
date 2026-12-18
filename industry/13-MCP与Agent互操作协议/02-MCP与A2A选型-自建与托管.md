# MCP 与 A2A 选型-自建与托管

> **一句话结论**：工具/数据接入就 **MCP**，跨组织 Agent 协作才加 **A2A**；自建 Server 按语言选框架（Python → FastMCP 或官方 SDK；TS/Go/.NET → 官方 SDK），本地用 stdio、远程用 **Streamable HTTP + OAuth 2.1 资源服务器**；Server 超过 3 个或跨团队时上 **MCP 网关 + 白名单/Registry 审计**；**不要把 ACP（已归档）或 docker/mcp-gateway（已归档）写进新方案**。

- **深度**：★
- **所属**：industry / 13-MCP 与 Agent 互操作协议
- **依赖**：[[01-MCP生态全景-官方实现与网关]]、[[07-MCP安全性设计]]
- **后续**：[[02-授权选型-OAuth连接器与策略引擎]]

---

## 0. 这个问题在问什么

「我们的 MCP Server 用 FastMCP 还是官方 SDK？远程部署怎么鉴权？多个 server 怎么管？要不要上 A2A？」—— 面试官要听的是**协议边界 + 工程取舍 + 安全治理**，不是背 SDK 名称。

## 1. 核心框架

```
MCP / A2A 选型漏斗

① 场景是什么？  单 Agent 调工具/数据 → MCP；Agent 委托另一个独立 Agent（尤其跨组织）→ A2A
      ↓
② 部署形态？    本机单用户 → stdio；远程/多用户 → Streamable HTTP + OAuth 2.1 资源服务器
      ↓
③ Server 语言？ Python → FastMCP（快）或官方 python-sdk（可控）；TS/Go/.NET → 官方 SDK
      ↓
④ 治理规模？    ≤3 个 Server → 直接注册到客户端/配置；>3 或跨团队 → MCP 网关 + 白名单 + 审计
      ↓
⑤ 安全验收     工具描述与结果视为不可信 · 最小 scope · 禁止 token 透传 · 审计与限流
```

**选型对照表**

| 需求 | 首选 | 备选 | 不选的理由 |
|---|---|---|---|
| 快速写 Python MCP Server | FastMCP | 官方 python-sdk | 官方 SDK 样板多，适合需要精细控制协议时 |
| TS/Node 或边缘 | 官方 typescript-sdk | — | FastMCP 生态主要在 Python |
| Go/C# 服务 | 官方 go-sdk / csharp-sdk | — | 第三方封装少，官方一致性优先 |
| 本地工具（IDE/CLI） | stdio + 官方 SDK/FastMCP | — | 远程增加鉴权与会话复杂度 |
| 远程多租户 Server | Streamable HTTP + OAuth 2.1 | 企业网关前置鉴权 | stdio 不能远程；无鉴权不能多用户 |
| 多 Server 聚合 | `microsoft/mcp-gateway` 或自建（Kong/Envoy） | 客户端逐个配置 | docker/mcp-gateway 已归档，不宜新用 |
| 跨组织 Agent 协作 | A2A | 自定义 HTTP 协议（不推荐） | 只有内部工具调用 → 用 MCP 即可，无需 A2A |
| Server 发现 | 公共 Registry + 企业白名单 | 内部目录 | 直接信任公共 Registry 有供应链风险 |

## 2. 最小模板

```python
def choose_mcp_stack(*, language: str = "python", remote: bool = False,
                     need_auth: bool = False, server_count: int = 1,
                     cross_org: bool = False) -> dict:
    server = {
        "python": "FastMCP（高层，开发快）或官方 python-sdk（低层可控）",
        "ts": "官方 typescript-sdk",
        "go": "官方 go-sdk",
        "csharp": "官方 csharp-sdk",
    }.get(language, "官方 SDK")
    remote = remote or need_auth
    transport = ("Streamable HTTP + OAuth 2.1（资源服务器，最小 scope）"
                 if remote else "stdio（本地，免网络鉴权）")
    gateway = "none"
    if server_count > 3:
        gateway = "microsoft/mcp-gateway 或自建（Kong/Envoy/自研）：白名单 + 审计 + 限流"
    protocol = "MCP + A2A（跨组织 Agent 任务协作）" if cross_org else "MCP"
    return {"server": server, "transport": transport, "gateway": gateway,
            "protocol": protocol,
            "auth": "必须（远程/多用户）" if remote else "本地按需（仍建议最小权限）"}


a = choose_mcp_stack()
assert a["transport"].startswith("stdio") and a["gateway"] == "none" and a["protocol"] == "MCP"
b = choose_mcp_stack(remote=True)
assert b["transport"].startswith("Streamable HTTP") and b["auth"] == "必须（远程/多用户）"
assert choose_mcp_stack(server_count=5)["gateway"].startswith("microsoft/mcp-gateway")
assert choose_mcp_stack(cross_org=True)["protocol"].startswith("MCP + A2A")
assert choose_mcp_stack(language="ts")["server"] == "官方 typescript-sdk"
print("5 个远程 Server、跨团队：", choose_mcp_stack(remote=True, server_count=5)["gateway"])
```

## 3. 变体与权衡

| 组合方案 | 组成 | 优点 | 代价 | 何时不用 |
|---|---|---|---|---|
| 本地 stdio 工具 | 官方 SDK/FastMCP + IDE/CLI | 零网络、开发快、延迟低 | 不能共享/多租户；无网络鉴权 | 团队共享服务 |
| 远程 MCP Server | Streamable HTTP + OAuth 2.1 + 审计日志 | 多用户、可跨服务、可鉴权限流 | 安全面大：令牌、会话、注入、越权 | 单机个人工具 |
| MCP 网关聚合 | microsoft/mcp-gateway / 自建 | 统一入口、集中鉴权与审计、工具分组 | 新组件运维、单点、成熟度需评估 | 1–2 个本地 server |
| 托管连接器平台 | Composio / Arcade / Nango（见 15 赛道） | 现成 OAuth 连接器与凭据托管 | 数据经第三方、许可（Nango ELv2）、锁定 | 敏感系统/需自托管 |
| A2A 跨组织 | A2A SDK + Agent Card + 任务生命周期 | 标准化 Agent 互操作 | 生态早期、信任与计费模型未成熟 | 内部工具调用 |

## 4. 坑与边界

- **安全三座大山**：工具投毒（恶意描述/隐藏指令）、间接注入（工具返回内容含指令）、混淆代理（拿高权限 token 做别的）；对策：最小 scope、每 server 独立凭据、输出隔离、人工审批高危工具（回 D6）。
- **不要远程裸奔**：无鉴权的远程 MCP Server 等于公开你的内网工具；至少 OAuth 2.1 或企业网关鉴权 + mTLS/内网。
- **Token 处理**：不要把用户 token 透传给下游 MCP Server（confused deputy）；用 server 自身凭据或显式授权交换。
- **工具数量与 schema**：工具太多会降低选对率与撑爆上下文；分组/动态加载/描述消歧（回 D7-05）。
- **规范演进**：2026 的无状态核心/Tasks/MCP Apps 会影响 server 实现；客户端/服务端版本对齐测试。
- **归档项目**：docker/mcp-gateway（2026-11）、ACP（2025-08）不要用于新项目。

## 5. 面试问答

**Q1：写一个生产可用的 MCP Server，你会怎么做？**
A：Python 用 FastMCP 起步（或官方 SDK 精细控制）；工具 schema 写清边界与示例、错误可行动；本地 stdio、远程 Streamable HTTP + OAuth 2.1 资源服务器；按只读/写/高危分级，写操作走审批；输出当不可信内容；加审计日志与限流；用 Inspector 调试并写契约测试。
- 追问：为什么远程不用 SSE 了？→ 规范已转向 Streamable HTTP 作为远程传输（以官方 spec 为准）；SSE 旧实现在迁移中。

**Q2：多个团队各自写 MCP Server，怎么避免失控？**
A：统一网关 + 白名单/目录（内部 registry）、每个 server 独立身份与最小 scope、集中审计与限流、工具清单做评审与去重（同功能合并）、客户端按任务动态加载工具组。Server 多的组织还要设 owner 与下线流程。
- 追问：要不要上 A2A？→ 内部 server 还是 MCP；只有当某个团队的服务本身是"另一个 Agent"、需要跨组织任务委托时才上 A2A。

**Q3：MCP 网关会不会成为单点和攻击面？**
A：会：需多副本、限流、超时与降级（客户端直连白名单 server 的逃生路径）；网关本身要做鉴权、日志脱敏、最小权限。小规模（≤3 server）不急着上网关，用客户端配置 + 白名单即可。

## 6. 关联卡片

- 原理：[[07-MCP安全性设计]]、[[05-MCP与FC的正交关系]]、[[02-A2A与MCP的关系]]、[[06-任务生命周期与结果回收]]
- 同层：[[01-MCP生态全景-官方实现与网关]]、[[02-授权选型-OAuth连接器与策略引擎]]、[[01-护栏生态全景-模型与规则引擎]]
- 落地：[[03-写一个MCP-Server]]、[[04-写一个MCP-Client]]、[[03-工具分层与分组]]、[[04-工具权限的分组治理]]（D7）

## 待补 TODO

- [ ] 补 OAuth 2.1 资源服务器最小实现与 token audience 校验清单
- [ ] 补 mcp-gateway 与自建网关（Kong/Envoy）的鉴权/审计方案对比
- [ ] 补 MCP 工具投毒/间接注入的防线测试（仅占位符，不含载荷）
