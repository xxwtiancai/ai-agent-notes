# MCP 原理：三种原语与传输

> **一句话结论**：MCP 是「Agent 接工具的 USB 标准」—— 用 client/server 架构把工具、资源、提示模板统一成三种原语；它解决的是**工具生态碎片化**，不是替代 Function Calling。

- **深度**：★★★
- **所属**：[[M03-工具调用协议与Skills]]
- **依赖**：[[01-Function-Calling原理-模型如何选工具]]
- **后续**：[[06-手写一个MCP-Server]]

---

## 0. 这个问题在问什么

MCP 是 2026 年面试绕不开的题（字节 / 腾讯 / 京东 / 阿里 / 抖音都问过）。
面试官想听的：**它解决了什么问题、三种原语各自谁控制、传输方式怎么选、和 FC 什么关系**。
（注意：MCP 规范在演进，引用要标版本 —— 本文提到的行为以规范原文为准，**规范版本号见 modelcontextprotocol.io**。）

## 1. 核心框架

```
MCP 的 client/server 架构

  ┌────────────────────────┐        ┌────────────────────────┐
  │  Host（你的 Agent 应用） │        │   MCP Server（工具方）  │
  │  ┌──────────────────┐  │  JSON  │  ┌──────────────────┐  │
  │  │  MCP Client      │◀─┼────────┼─▶│   tools           │  │
  │  └──────────────────┘  │  RPC   │  │   resources       │  │
  └────────────────────────┘        │   │   prompts         │  │
                                     └──────────────────┘
```

**三种原语（谁控制是关键）**：

| 原语 | 谁控制 | 用途 | 例子 |
|---|---|---|---|
| **Tools** | 模型控制 | 让模型调用的能力（有副作用） | 查天气、发邮件、执行 SQL |
| **Resources** | 应用控制 | 给模型提供的只读数据 | 文件内容、数据库 schema |
| **Prompts** | 用户控制 | 预置的交互模板 | 「总结这份文档」的模板 |

**三种传输方式**：

| 传输 | 适用 | 优点 | 何时不用 |
|---|---|---|---|
| **stdio** | 本地进程（工具和 Agent 同机） | 最简单、零网络开销 | 远程服务 |
| **HTTP + SSE** | 远程服务（早期方案） | 支持远程 | 需要长连接，运维复杂 |
| **Streamable HTTP** | 远程服务（新规范推荐） | 更简洁，支持流式 | 本地场景没必要 |

**要点**：

1. **MCP 的解决对象是「工具生态碎片化」** —— 没有 MCP 前，每个框架自己的工具注册格式，接一个工具要写一遍；MCP 让「一次实现，多处接入」。
2. **它不替代 Function Calling** —— MCP 管「工具怎么被标准化接入」，FC 管「模型怎么表达调工具的意图」；MCP Server 暴露的工具，最终还是通过 FC 告诉模型的（见 [[08-FC-MCP-Skill-Subagent四者边界]]）。
3. **三种原语都进上下文** —— 工具/资源/提示最终都是给模型看的文本，所以它们都占上下文预算（见 M04）。
4. **传输选型很简单**：本地用 stdio，远程用 Streamable HTTP，SSE 是过渡方案。

## 2. 最小模板

```python
# 用「JSON-RPC 消息」看懂 MCP 的三种原语（不依赖 SDK，看懂协议即可）
tools_list_resp = {
    "jsonrpc": "2.0", "id": 1,
    "result": {"tools": [
        {"name": "get_weather", "description": "查询城市天气",
         "inputSchema": {"type": "object", "properties": {"city": {"type": "string"}}}}
    ]}
}
resource_read_resp = {
    "jsonrpc": "2.0", "id": 2,
    "result": {"contents": [{"uri": "file:///policy.md", "mimeType": "text/markdown",
                             "text": "年假 5 天"}]}
}
prompt_get_resp = {
    "jsonrpc": "2.0", "id": 3,
    "result": {"messages": [{"role": "user", "content": {"type": "text",
              "text": "请总结这份文档"}}]}
}

# 自测：三种原语返回结构各不相同；tools 的 inputSchema 就是 FC 用的 schema
assert "tools" in tools_list_resp["result"]
assert "contents" in resource_read_resp["result"]
assert "messages" in prompt_get_resp["result"]
print("tools / resources / prompts 三种原语的结构都已经清楚了")
print("传输：stdio（本地）/ Streamable HTTP（远程推荐）/ SSE（过渡）")
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 本地 stdio server | 本地工具、IDE 插件、开发调试 | 进程管理开销 | 远程 / 多租户 |
| 远程 Streamable HTTP | 云端工具、多客户端共享 | 要鉴权、要部署 | 单机 |
| SSE | 兼容旧实现 | 长连接运维 | 新项目 |
| 自研协议 | 极简单场景 | 生态不通用 | 能用 MCP 就用 MCP |

**选择判据**：**本地优先 stdio，远程优先 Streamable HTTP**；能复用现成 MCP Server 就别自己写。

## 4. 坑与边界

- ⚠️ **以为 MCP 取代 FC** —— 两者正交，MCP 的工具最终还要靠 FC 表达调用意图。
- ⚠️ **不标规范版本** —— 传输、原语在演进，写行为差异要标版本。
- ⚠️ **把 MCP 当「绕开鉴权」的接口** —— 远程 MCP Server 一样要鉴权（见 [[07-MCP安全设计-鉴权权限边界审计]]）。
- ⚠️ **工具塞太多进上下文** —— MCP 不解决「工具多了选不对的问题」，治理靠检索/分层。
- ⚠️ **忽略 MCP Server 的失败模式** —— 它也是外部依赖，要超时、重试、隔离。

## 5. 面试问答

**Q1：MCP 是什么？主要作用是什么？（字节 / 腾讯 / 京东 / 阿里 / 抖音）**

**A**：MCP（Model Context Protocol）是一套让 Agent 接入外部工具/数据源的开放协议。架构是 client/server：你的 Agent 是 host，内置 MCP client；工具方实现 MCP server。它定义了三种原语：tools（模型控制，可调用的能力）、resources（应用控制，只读数据）、prompts（用户控制，预置模板），以及三种传输：stdio、HTTP+SSE、Streamable HTTP。它解决的是工具生态碎片化 —— 没有 MCP 之前，每个框架的工具格式都不同，接一次写一遍。

> **追问 1**：MCP 和 Function Calling 是什么关系？
> **答**：正交。MCP 管「工具怎么被标准化接入」，FC 管「模型怎么表达调用意图」。MCP Server 暴露的工具，最终还是要以 FC 的形式进入上下文，让模型选择并输出调用意图。
>
> **追问 2**：MCP 的通信方式有哪些？（阿里）怎么选？
> **答**：stdio 适合本地进程（最简单，零网络）；HTTP+SSE 是早期远程方案；Streamable HTTP 是新推荐的远程方案。选型很直接：本地用 stdio，远程用 Streamable HTTP。

**Q2：MCP 解决什么问题？它现在为什么讨论热度下降了？**

**A**：它解决的是「工具接入标准不统一」。热度下降不等于技术过时 —— 一方面它成为事实标准后「不值得再讨论」，另一方面 Agent 侧的工具治理（Skills、渐进式披露）成了新热点。要能分清「热度」和「价值」。

> **追问**：那你还用 MCP 吗？
> **答**：用，特别是跨框架接入外部工具时（一次实现多处复用）。但工具很多时仍要做治理 —— MCP 不解决「选错工具」的问题。

## 6. 关联卡片

- [[06-手写一个MCP-Server]]
- [[07-MCP安全设计-鉴权权限边界审计]]
- [[08-FC-MCP-Skill-Subagent四者边界]]
- 深潜层：[[D7-工具与协议生态]]（MCP 协议实现）
- 深潜层：[[D6-安全与权限]]（MCP 安全）

## 待补 TODO

- [ ] 核对 MCP 规范版本号与各传输的引入版本
- [x] 2026 新特性名称以官方 spec 变更日志为准（无状态核心 / Tasks / MCP Apps 等提法，见 D7·03 卡片 08）
- [ ] 补 MCP Server 的最小 Python SDK 示例（标版本）
