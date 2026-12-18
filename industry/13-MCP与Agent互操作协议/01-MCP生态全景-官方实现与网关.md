# MCP 生态全景-官方实现与网关

> **一句话结论**：MCP 已从 Anthropic 项目变成 **Linux 基金会 AAIF 托管的中立协议**（2025-12）；实现侧有官方 SDK（Python/TS/Go/C#）与高层框架 **FastMCP**，调试用 **Inspector**，发现有 **Registry**，多 Server 治理用 **MCP 网关**（`microsoft/mcp-gateway` 活跃、`docker/mcp-gateway` 已归档）；Agent 间协作另有 **A2A**（Linux 基金会）；ACP 已归档。

- **深度**：◆
- **所属**：industry / 13-MCP 与 Agent 互操作协议
- **依赖**：[[05-MCP与FC的正交关系]]、[[07-MCP安全性设计]]
- **后续**：[[02-MCP与A2A选型-自建与托管]]

---

## 0. 这个问题在问什么

「MCP 现在谁在管？自己写 server 用官方 SDK 还是 FastMCP？多 Server 怎么治理？A2A 和 MCP 什么关系？」—— 面试官要听：协议治理与版本状态、官方生态与框架取舍、网关/Registry 的位置、以及安全边界（别把 MCP 说成万能插件）。

## 1. 核心框架

```
MCP 生态分层（2026-12）

  协议与治理     MCP 规范（Anthropic 2024-11 发布 → 2025-12 捐赠 AAIF / Linux 基金会）
                方向：无状态核心 · Tasks(异步长任务) · MCP Apps(UI 扩展) · OAuth 2.1 授权（以 spec 为准）
                互操作：A2A（Google → Linux 基金会）做跨组织 Agent 协作；ACP 已归档
       │
  SDK / 框架     官方 python-sdk · typescript-sdk · go-sdk · csharp-sdk
                高层框架：FastMCP（Python，装饰器 + 认证/部署便利）
       │
  工具与调试     Inspector（调试/检查）· Registry（社区 Server 发现）
       │
  网关 / 治理    microsoft/mcp-gateway（代理/聚合/鉴权）· 自建（Kong/Envoy/自研）
                已归档：docker/mcp-gateway(2026-11) · ACP(2025-08)
```

**A. 协议与官方仓库**（★ 与状态：GitHub API 2026-12-18）

| 项目 | 维护方 | 许可证 | 定位 | 核心优势 | 软肋 / 状态 |
|---|---|---|---|---|---|
| `modelcontextprotocol/servers` ★93.0k | MCP / AAIF（Linux 基金会） | MIT → Apache-2.0 过渡（以 LICENSE 为准） | 参考 servers + 规范入口 | 官方参考实现、生态最大、示例全 | 参考实现面向演示，生产要加固鉴权/沙箱/审计 |
| `python-sdk` ★25.2k | MCP / AAIF | MIT（过渡中） | 官方 Python SDK | 协议一致性、低层可控 | 需要自己写样板/鉴权/部署 |
| `typescript-sdk` ★13.9k | MCP / AAIF | Apache-2.0（过渡中） | 官方 TS SDK | Node/边缘/浏览器生态 | 同为低层，需要封装 |
| `go-sdk` ★5.5k / `csharp-sdk` ★4.7k | MCP / AAIF | Apache-2.0（过渡中） | 官方 Go / .NET SDK | 云原生与 .NET 企业栈 | 生态较新 |
| `inspector` ★11.5k | MCP / AAIF | Apache-2.0（过渡中） | 调试工具 | 浏览 tools/resources/prompts、手动调用测试 | 开发工具，非生产组件 |
| `registry` ★7.6k | MCP / AAIF | Apache-2.0（过渡中） | Server 注册/发现 | 标准化元数据、便于发现 | 公共 registry 的信任与安全审核需自担 |
| FastMCP ★29.1k | Prefect（社区起源） | Apache-2.0 | Python 高层框架 | 装饰器开发体验极好、客户端/服务端/鉴权/部署便利、社区大 | 额外抽象与代码生成；与最新 spec 的同步需核对 |

**B. Agent 间协议与网关**

| 项目 | 维护方 | 许可证 | 定位 | 核心优势 | 状态 / 注意 |
|---|---|---|---|---|---|
| A2A ★27.0k | Google 发起 → Linux 基金会 | Apache-2.0 | Agent-to-Agent 协议（Agent Card、Task 生命周期、流式） | 跨组织/跨厂商 Agent 协作、与 MCP 互补（Agent vs 工具） | 活跃；生态早期，互操作一致性需验证 |
| ACP ★1.0k | IBM / BeeAI 社区 | Apache-2.0 | Agent 通信协议 | 早期探索 | **已归档（2025-08）**，新项目不选 |
| `microsoft/mcp-gateway` ★944 | Microsoft | MIT | MCP 反向代理/管理 | 多 server 聚合、会话/鉴权/路由思路 | 较新，功能与生产成熟度需评估 |
| `docker/mcp-gateway` ★1.7k | Docker | MIT | MCP CLI 插件/网关 | 容器化 MCP 管理 | **已归档（2026-11）** |

> 规范细节（协议版本、Tasks、MCP Apps、stateless 核心、OAuth 2.1 授权流）以官方 MCP 文档与仓库当前版本为准；本卡不写死尚未稳定的字段。

## 2. 最小模板

```python
# MCP / 互操作组件目录（2026-12-18 快照）
MCP = {
    "servers":            {"role": "reference", "lang": "any",    "license": "MIT->Apache-2.0", "state": "active"},
    "python-sdk":         {"role": "sdk",       "lang": "python", "license": "MIT",             "state": "active"},
    "typescript-sdk":     {"role": "sdk",       "lang": "ts",     "license": "Apache-2.0",      "state": "active"},
    "go-sdk":             {"role": "sdk",       "lang": "go",     "license": "Apache-2.0",      "state": "active"},
    "csharp-sdk":         {"role": "sdk",       "lang": "csharp", "license": "Apache-2.0",      "state": "active"},
    "fastmcp":            {"role": "framework", "lang": "python", "license": "Apache-2.0",      "state": "active"},
    "inspector":          {"role": "devtool",   "lang": "ts",     "license": "Apache-2.0",      "state": "active"},
    "registry":           {"role": "registry",  "lang": "ts",     "license": "Apache-2.0",      "state": "active"},
    "a2a":                {"role": "protocol",  "lang": "any",    "license": "Apache-2.0",      "state": "active"},
    "acp":                {"role": "protocol",  "lang": "any",    "license": "Apache-2.0",      "state": "archived"},
    "ms-mcp-gateway":     {"role": "gateway",   "lang": "go",     "license": "MIT",             "state": "active"},
    "docker-mcp-gateway": {"role": "gateway",   "lang": "go",     "license": "MIT",             "state": "archived"},
}


def mcp(*, role=None, lang=None, active_only=True):
    return sorted(
        k for k, v in MCP.items()
        if (role is None or v["role"] == role)
        and (lang is None or v["lang"] == lang)
        and (not active_only or v["state"] == "active")
    )


assert mcp(role="sdk") == ["csharp-sdk", "go-sdk", "python-sdk", "typescript-sdk"]
assert "acp" not in mcp(role="protocol") and "acp" in mcp(role="protocol", active_only=False)
assert "docker-mcp-gateway" not in mcp(role="gateway")
assert mcp(role="framework", lang="python") == ["fastmcp"]
print("活跃网关:", mcp(role="gateway"))
```

## 3. 变体与权衡

| 路线 | 代表 | 优势 | 代价 | 何时不用 |
|---|---|---|---|---|
| 官方低层 SDK | python-sdk / typescript-sdk / go-sdk | 与规范同步、控制力强 | 样板代码多、认证部署要自己搭 | 快速开发/小团队 |
| 高层框架 | FastMCP | 装饰器写法快、客户端/服务端/部署/认证工具齐 | 多一层抽象，版本兼容需跟进 | 需要严格控制协议细节 |
| 本地 stdio Server | 官方 SDK 示例 | 零网络、开发简单 | 不能远程/多租户；无鉴权 | 多用户/远程接入 |
| 远程 HTTP Server + OAuth | 官方 SDK + 授权规范 | 可跨网络/多租户、可审计 | 认证、会话、限流与安全复杂 | 本机单用户工具 |
| 网关聚合 | microsoft/mcp-gateway 或自建 | 统一入口、鉴权、审计、路由 | 新组件与运维；成熟度需评估 | 只有 1–2 个本地 server |
| A2A | A2A SDK | 跨组织 Agent 任务协作、Agent 发现 | 生态早期、要额外信任框架 | 只是工具调用（用 MCP 即可） |

## 4. 坑与边界

- **安全是主战场**：工具描述投毒、工具返回里的间接注入、混淆代理（拿高权限 Server 的凭据干别的事）、Token 透传；需权限最小化、Server 白名单、输出当作不可信内容（回 D6/D7 安全卡）。
- **Registry 信任**：公共 Registry 上的 Server 要审来源与权限；企业内建白名单与签名/哈希校验。
- **许可与治理变化**：MCP 仓库在 MIT→Apache-2.0 过渡期；MCP 归 AAIF（Linux 基金会）；别用旧文章说「Anthropic 的 MCP」。
- **网关状态**：docker/mcp-gateway 已归档、microsoft/mcp-gateway 较新；自建网关（Kong/Envoy）也是选项。
- **版本兼容**：2026 规范方向（无状态核心、Tasks、MCP Apps）会改变服务端写法；client/server 版本对齐测试要做。
- **不是所有工具都该 MCP**：本地强耦合工具/极低延迟场景直连函数即可；MCP 胜在标准化与复用。

## 5. 面试问答

**Q1：MCP 和 Function Calling 是什么关系？**
A：Function Calling 是模型侧「输出结构化调用意图」的能力；MCP 是工具/数据接入的协议（Server 暴露 tools/resources/prompts，Client 发现与调用）。两者正交：模型用 FC 决定调用，MCP 负责工具从哪来、怎么连。MCP 工具最终仍转换成 FC schema 给模型。
- 追问：用了 MCP 还用写 FC schema 吗？→ 不用手写：Client 从 MCP Server 拉 schema 转成模型工具定义；但 schema 质量仍影响选对工具（回 D7 ACI）。

**Q2：多 MCP Server 怎么治理？**
A：先分级（只读/写/高危）、白名单、最小权限凭据；统一走网关做鉴权、审计、限流与路由；工具过多时用检索/分组或按任务动态加载。自建 1–2 个 server 不需要网关，超过 5 个或跨团队再上。
- 追问：MCP 网关和 API 网关区别？→ API 网关管 HTTP API；MCP 网关理解 MCP 会话/工具/资源语义（握手、工具列表、上下文），但同样要做鉴权/限流/审计。

**Q3：什么时候需要 A2A 而不是 MCP？**
A：MCP 让 Agent 调用工具/数据；A2A 让一个 Agent 把任务委托给另一个独立 Agent（跨组织/跨厂商、有自己的身份与 Agent Card）。内部两个 agent 服务通常直接 API/MCP 就够；跨组织协作才需要 A2A 的发现与任务生命周期。

## 6. 关联卡片

- 原理：[[05-MCP与FC的正交关系]]、[[07-MCP安全性设计]]、[[01-A2A是什么与Agent-Card]]、[[02-A2A与MCP的关系]]、[[08-2026规范新特性-无状态核心Tasks-MCPApps]]
- 同层：[[02-MCP与A2A选型-自建与托管]]、[[02-授权选型-OAuth连接器与策略引擎]]
- 落地：[[03-写一个MCP-Server]]（D7）、[[04-写一个MCP-Client]]

## 待补 TODO

- [ ] 核对 MCP 规范当前版本与 2026 新特性（无状态/Tasks/MCP Apps）状态
- [ ] 补 Registry 信任模型与签名校验的验证方法
- [ ] 补 `microsoft/mcp-gateway` 的最小部署与鉴权配置验证
