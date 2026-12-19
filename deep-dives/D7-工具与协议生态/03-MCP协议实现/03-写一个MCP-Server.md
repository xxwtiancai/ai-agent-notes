# 写一个MCP-Server

> **一句话结论**：最小可用的 MCP Server = **stdio 逐行 JSON-RPC** + 处理 `initialize` / `tools/list` / `tools/call` / `resources/*` / `prompts/*`；**stdout 只走协议**（日志写 stderr）；代码里要有 **2 tool + 1 resource + 1 prompt**；*（协议版本以 MCP 规范 2025-06-18 为准，访问日期 2026-12-18；生产建议用官方 SDK，本卡用标准库演示协议细节）*

- **深度**：★★★
- **所属**：[[D7-工具与协议生态]] / 03-MCP协议实现
- **依赖**：[[02-传输方式-stdio-SSE-StreamableHTTP]]
- **后续**：[[04-写一个MCP-Client]]、[[05-MCP与FC的正交关系]]

---

## 0. 这个问题在问什么

「从零写一个 MCP Server 要写什么？」—— 要能跑通：初始化、列出工具、调用工具、读资源、取提示。

## 1. 核心框架

```
stdio Server 骨架

  stdin 逐行 JSON-RPC 请求
     │  initialize                → 返回 protocolVersion + capabilities + serverInfo
     │  notifications/initialized → 无响应（通知）
     │  tools/list                → 工具清单（name / description / inputSchema）
     │  tools/call                → {content:[{type,text}], isError}
     │  resources/list / read     → 资源清单 / 资源内容
     │  prompts/list / get        → 提示模板清单 / 展开后的消息
     ▼
  stdout 逐行 JSON-RPC 响应（错误用 error 字段）

目录结构（单文件也能起步）
  server.py  ·  pyproject.toml（若用 SDK）  ·  README.md（启动方式与工具说明）
```

**调试方法**：直接管道喂请求 `printf '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n' | python3 server.py`；或用官方 Inspector / 支持 MCP 的客户端连。

**常见坑**：stdout 写日志、忘记 `inputSchema`、`tools/call` 返回结构不对（必须是 `content` 数组 + `isError`）、不处理未知方法（应返回 JSON-RPC error 而不是崩溃）。

## 2. 最小模板

```python
import json, sys

PROTOCOL_VERSION = "2025-06-18"   # 以规范原文为准

TOOLS = [
    {"name": "search_orders",
     "description": "按手机号后四位查询订单；不用于批量导出",
     "inputSchema": {"type": "object",
                     "properties": {"phone_tail": {"type": "string", "description": "后四位，例如 1234"}},
                     "required": ["phone_tail"]}},
    {"name": "get_weather",
     "description": "查询城市当前天气；不用于历史天气",
     "inputSchema": {"type": "object",
                     "properties": {"city": {"type": "string", "description": "城市名，例如 北京"}},
                     "required": ["city"]}},
]
RESOURCES = [{"uri": "kb://refund-policy", "name": "退款政策",
              "mimeType": "text/markdown", "description": "客服退款政策文档"}]
PROMPTS = [{"name": "summarize_ticket", "description": "汇总工单并给出处理建议",
            "arguments": [{"name": "ticket_id", "required": True}]}]
ORDERS = {"1234": [{"id": "SO-1", "status": "已发货"}]}

def handle(method, params):
    if method == "initialize":
        return {"protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}, "resources": {}, "prompts": {}},
                "serverInfo": {"name": "demo-server", "version": "0.1.0"}}
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        name, args = params.get("name"), params.get("arguments", {})
        if name == "search_orders":
            rows = ORDERS.get(args.get("phone_tail", ""), [])
            return {"content": [{"type": "text", "text": json.dumps(rows, ensure_ascii=False)}], "isError": False}
        if name == "get_weather":
            return {"content": [{"type": "text", "text": f"{args.get('city')}: 晴 22C"}], "isError": False}
        return {"content": [{"type": "text", "text": f"未知工具: {name}"}], "isError": True}
    if method == "resources/list":
        return {"resources": RESOURCES}
    if method == "resources/read":
        if params.get("uri") == "kb://refund-policy":
            return {"contents": [{"uri": "kb://refund-policy", "mimeType": "text/markdown",
                                  "text": "# 退款政策\n单笔退款≤1000元"}]}
        raise KeyError("resource not found")
    if method == "prompts/list":
        return {"prompts": PROMPTS}
    if method == "prompts/get":
        tid = (params.get("arguments") or {}).get("ticket_id")
        return {"description": "汇总工单",
                "messages": [{"role": "user", "content": {"type": "text", "text": f"请汇总工单 {tid}"}}]}
    raise KeyError(f"unknown method: {method}")

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        try:
            res = handle(req.get("method"), req.get("params") or {})
            if res is None:
                continue                                  # 通知无响应
            resp = {"jsonrpc": "2.0", "id": req.get("id"), "result": res}
        except Exception as e:
            resp = {"jsonrpc": "2.0", "id": req.get("id"),
                    "error": {"code": -32601, "message": str(e)}}
        sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
        sys.stdout.flush()

if __name__ == "__main__":
    # 自测（不启动 stdio 循环时直接验证 handle）
    assert handle("tools/call", {"name": "search_orders", "arguments": {"phone_tail": "1234"}})["content"][0]["text"].find("SO-1") >= 0
    assert handle("tools/call", {"name": "nope", "arguments": {}})["isError"] is True
    assert handle("notifications/initialized", {}) is None
    assert handle("prompts/get", {"arguments": {"ticket_id": "T1"}})["messages"][0]["role"] == "user"
    assert len(handle("tools/list", {})["tools"]) == 2
    main()
```

自测（管道喂三条请求，应输出三行响应，且 `tools/list` 有 2 个工具）：

```bash
printf '%s\n' \
 '{"jsonrpc":"2.0","id":1,"method":"initialize"}' \
 '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
 '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get_weather","arguments":{"city":"北京"}}}' \
 | python3 server.py
```

## 3. 变体与权衡

| 实现方式 | 工作量 | 可控性 | 何时用 |
|---|---|---|---|
| 标准库手写 JSON-RPC | 中 | 高（懂协议） | 学习 / 极简环境 |
| 官方 SDK（Python / TS） | 低 | 中 | 生产首选 |
| 框架自带的 MCP 封装 | 最低 | 低 | 用现成框架时 |

**选择判据**：**生产用官方 SDK；但协议语义要懂到能手写**（面试与排错要用）。

## 4. 坑与边界

- ⚠️ **代码跑不通** —— 施工图常见错误；上面的模板可直接跑。
- ⚠️ **stdout 写日志** —— 协议通道被污染，客户端解析失败。
- ⚠️ **`tools/call` 返回结构不对** —— 必须是 `{content:[...], isError: bool}`。
- ⚠️ **不标规范版本** —— 必须标 `PROTOCOL_VERSION` 与出处。
- ⚠️ **把工具权限写进 Server** —— 权限判定属于客户端 / 宿主（D6 · 03、D2 · 02）。
- ⚠️ **工具里直接拼用户输入执行** —— 输入校验与不可信内容处理见 [[07-MCP安全性设计]]。
- **边界**：Server 的传输配置归 [[02-传输方式-stdio-SSE-StreamableHTTP]]；客户端见 [[04-写一个MCP-Client]]。

## 5. 面试问答

**Q：一个 MCP Server 要实现哪些方法？**

**A**：核心是 `initialize`（返回 protocolVersion、capabilities、serverInfo）、`tools/list`、`tools/call`（返回 content 数组 + isError）；如果提供 resources 就实现 `resources/list` / `resources/read`，提供 prompts 就实现 `prompts/list` / `prompts/get`；通知类消息（比如 initialized）不需要响应。stdio 模式下 stdin 逐行读 JSON-RPC、stdout 逐行写响应，日志必须走 stderr。生产用官方 SDK，但手写一遍是为了懂协议细节与排错。

> **追问**：stdout 混进日志会怎样？
> **A**：协议直接解析失败 —— 客户端读到非 JSON 行会报错甚至断连。所以 stdout 只能走协议，调试日志一律 stderr。

## 6. 关联卡片

- [[02-传输方式-stdio-SSE-StreamableHTTP]]
- [[04-写一个MCP-Client]]
- [[05-MCP与FC的正交关系]]
- [[07-MCP安全性设计]]
- 入门版：[[05-MCP原理-三种原语与传输]]

## 待补 TODO

- [ ] 补用官方 SDK 写同一 Server 的对照（标 SDK 版本）
- [ ] 补 resources/subscribe 等更完整的能力说明
