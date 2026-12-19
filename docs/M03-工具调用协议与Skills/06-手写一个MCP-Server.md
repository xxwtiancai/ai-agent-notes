# 手写一个 MCP Server

> **一句话结论**：MCP Server 就是「一个能按 JSON-RPC 说话的进程」—— 暴露三种原语（工具/资源/提示），通过 stdio 或 HTTP 与 client 通信；最小实现不到 100 行，看懂之后用官方 SDK 只是省事。

- **深度**：★★
- **所属**：[[M03-工具调用协议与Skills]]
- **依赖**：[[05-MCP原理-三种原语与传输]]
- **后续**：[[07-MCP安全设计-鉴权权限边界审计]]

---

## 0. 这个问题在问什么

面试官问「MCP Server 具体怎么开发」（阿里），考的是你**有没有真动过手**。
很多人只会说「用 SDK 写」，但说不清 `initialize` 握手、`tools/list`、`tools/call` 这几步。

## 1. 核心框架

```
MCP Server 的生命周期（stdio 传输为例）

  client ──▶ initialize（协商版本与能力）──▶ server
         ◀─ 返回 capabilities ──
  client ──▶ tools/list ──▶ server           ← 告诉 client 我有哪些工具
         ◀─ tools[] ──
  client ──▶ tools/call {name, arguments} ──▶ server
         ◀─ { content: [...] } ──            ← 返回结果
  client ──▶ resources/list / prompts/list（按需）
```

**要点**：

1. **协议就是 JSON-RPC 2.0**：每行一条 JSON（stdio 时常见为「按行分隔」），带 `id/method/params`。
2. **必须支持 `initialize`**：协商协议版本与能力（哪些原语可用）。
3. **工具的定义要带 `inputSchema`**（JSON Schema）—— 和 FC 的 schema 是同一件事。
4. **错误处理**：不认识的 method 返回 `-32601`；工具执行失败返回结构化错误内容而不是直接崩。
5. **有官方 SDK**，但先手写一遍能让你看懂 SDK 在封装什么。

## 2. 最小模板

```python
# 完整可运行版本见 code/M03/mcp_server.py（<=150 行，纯标准库 stdio JSON-RPC）
# 这里给出核心骨架，重点看「三种原语」各怎么响应
import json, sys

TOOLS = {
    "get_weather": {
        "description": "查询城市天气",
        "inputSchema": {"type": "object",
                        "properties": {"city": {"type": "string"}},
                        "required": ["city"]},
        "handler": lambda a: f"{a['city']} 晴",
    }
}
RESOURCES = {"file:///policy.md": "年假 5 天，病假 10 天"}
PROMPTS = {"summarize": "请用三句话总结下面的内容："}

def handle(method, params):
    if method == "initialize":
        return {"protocolVersion": "2025-06-18",
                "capabilities": {"tools": {}, "resources": {}, "prompts": {}},
                "serverInfo": {"name": "demo-server", "version": "0.1.0"}}
    if method == "tools/list":
        return {"tools": [{k: v for k, v in t.items() if k != "handler"}
                          for t in TOOLS.values()]}
    if method == "tools/call":
        t = TOOLS[params["name"]]                        # 未知工具要返回错误
        return {"content": [{"type": "text", "text": t["handler"](params["arguments"])}]}
    if method == "resources/read":
        return {"contents": [{"uri": params["uri"], "text": RESOURCES[params["uri"]]}]}
    if method == "prompts/get":
        return {"messages": [{"role": "user", "content": {"type": "text",
                "text": PROMPTS[params["name"]]}}]}
    raise KeyError(f"unknown method {method}")

# 自测：分别调三种原语
print(handle("tools/list", {})["tools"][0]["name"])
print(handle("tools/call", {"name": "get_weather", "arguments": {"city": "北京"}}))
print(handle("resources/read", {"uri": "file:///policy.md"})["contents"][0]["text"])
assert "inputSchema" in handle("tools/list", {})["tools"][0] and "handler" not in handle("tools/list", {})["tools"][0]
assert "晴" in handle("tools/call", {"name": "get_weather", "arguments": {"city": "北京"}})["content"][0]["text"]
assert "年假" in handle("resources/read", {"uri": "file:///policy.md"})["contents"][0]["text"]
try:
    handle("tools/call", {"name": "nope", "arguments": {}})
    raise SystemExit("未知工具应抛错")
except KeyError:
    pass
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 手写 JSON-RPC（stdio） | 学习、极简工具 | 要自己处理协议细节 | 生产 |
| 官方 SDK | 生产 | 多一个依赖 | 想学习协议 |
| 远程 Streamable HTTP | 多客户端共享 | 要部署、鉴权 | 本机工具 |
| 直接写 FC 工具（不走 MCP） | 只在单一框架用 | 无法复用 | 要跨框架复用 |

**选择判据**：**生产用官方 SDK + stdio（本地）/ Streamable HTTP（远程）**；手写只用于学习或极简场景。

## 4. 坑与边界

- ⚠️ **没实现 `initialize`** —— 客户端不会继续握手。
- ⚠️ **工具定义缺 `inputSchema`** —— 客户端不知道怎么给参数。
- ⚠️ **不认识的 method 直接崩** —— 要返回 JSON-RPC 错误码。
- ⚠️ **工具 handler 抛异常没捕获** —— 会让整个 server 退出。
- ⚠️ **把资源内容全量返回** —— 资源也可能很大，要分页/裁剪。

## 5. 面试问答

**Q1：MCP Server 具体怎么开发？（阿里）**

**A**：MCP Server 本质是一个 JSON-RPC 2.0 服务。流程是：先 `initialize` 握手，协商版本与能力；然后回应 `tools/list`（返回工具名、描述、inputSchema）、`tools/call`（执行并返回 content）、`resources/list|read`、`prompts/list|get`。传输上本地用 stdio（最简单），远程用 Streamable HTTP。生产可以直接用官方 SDK；手写能看清协议本质。

> **追问 1**：工具调用出错了怎么返回？
> **答**：三种情况分开：不认识的 method 返回 JSON-RPC error（-32601）；工具执行失败返回带错误信息的 content（让模型能改）；参数不合法在 server 侧校验后返回可行动的提示。
>
> **追问 2**：stdio 和 HTTP 选哪个？
> **答**：同一台机器、本机工具用 stdio，零网络最简单；要给多客户端/远程用 Streamable HTTP，但要处理鉴权与部署。

**Q2：MCP 有多少种原语？能不能只实现 tools？**

**A**：三种：tools / resources / prompts。可以只实现一种 —— 只要 `initialize` 里声明 capabilities 就行，客户端按能力调用。tools 是最常用的；resources 适合给只读数据（文档、schema）；prompts 适合预置模板。

> **追问**：resources 和 tools 的区别是什么？
> **答**：职责与控制方不同：resources 是「只读数据、由应用决定注入」；tools 是「有副作用可执行、由模型决定调用」。把只读数据做成 resource 更安全也更省 token（不需要每次都走工具调用）。

## 6. 关联卡片

- [[05-MCP原理-三种原语与传输]]
- [[07-MCP安全设计-鉴权权限边界审计]]
- 深潜层：[[D7-工具与协议生态]]（MCP 协议实现深水区）
- 关联实验：`code/M03/mcp_server.py`

## 待补 TODO

- [ ] 核对 `protocolVersion` 的实际取值（标版本）
- [ ] 补官方 SDK 的最小 server 示例（标 SDK 版本）
- [ ] 补 resources 分页的协议细节
