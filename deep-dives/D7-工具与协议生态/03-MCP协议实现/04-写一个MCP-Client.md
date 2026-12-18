# 写一个MCP-Client

> **一句话结论**：MCP Client 要做四件事：**起连接（stdio 子进程 / HTTP）→ 握手（initialize + initialized 通知）→ 发现能力（tools/list、resources/list、prompts/list）→ 转发调用并处理错误**；集成点是「**把 tools/list 的结果转成 FC 的 schema**」；*（协议版本以 MCP 规范 2025-06-18 为准，访问日期 2026-12-18）*

- **深度**：★★
- **所属**：[[D7-工具与协议生态]] / 03-MCP协议实现
- **依赖**：[[03-写一个MCP-Server]]
- **后续**：[[05-MCP与FC的正交关系]]

---

## 0. 这个问题在问什么

「客户端这边要做什么？」—— 握手、发现、调用、错误处理，再和 Agent 的 FC 接上。

## 1. 核心框架

```
Client 生命周期

  ① 连接       stdio: 启动子进程；HTTP: 建客户端会话
  ② 握手       initialize（带协议版本 + clientInfo）→ 收 server capabilities
               → 发 notifications/initialized
  ③ 发现       tools/list / resources/list / prompts/list（按 server capabilities 挑）
  ④ 调用       tools/call / resources/read / prompts/get
  ⑤ 错误处理   断线重连、超时、JSON-RPC error、isError=true 的业务错误
  ⑥ 集成       tools/list 的 schema → 模型的 FC schema（名字 / 描述 / inputSchema）
```

**连接管理要点**

| 项 | 做法 | 不做会怎样 |
|---|---|---|
| 请求 id | 自增，和响应配对 | 并发下响应错配 |
| 超时 | 每个请求设超时（见 07 · 03） | 卡死 |
| 断线 | 检测 EOF → 标记不可用 → 重连 / 降级 | 工具静默失效 |
| 通知 | 无 id、不回响应 | 把通知当响应会卡住 |

## 2. 最小模板

```python
import json, subprocess, sys, threading

class StdioClient:
    def __init__(self, cmd: list[str]):
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     text=True, bufsize=1)
        self._id = 0
        self._lock = threading.Lock()

    def notify(self, method: str, params=None) -> None:
        msg = {"jsonrpc": "2.0", "method": method}
        if params:
            msg["params"] = params
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()

    def request(self, method: str, params=None) -> dict:
        with self._lock:
            self._id += 1
            rid = self._id
            msg = {"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}}
            self.proc.stdin.write(json.dumps(msg) + "\n")
            self.proc.stdin.flush()
            line = self.proc.stdout.readline()
            if not line:
                raise RuntimeError("MCP server 断开")
            resp = json.loads(line)
            if "error" in resp:
                raise RuntimeError(f"MCP error: {resp['error']}")
            return resp["result"]

    def initialize(self) -> dict:
        res = self.request("initialize", {"protocolVersion": "2025-06-18",
                                          "capabilities": {},
                                          "clientInfo": {"name": "demo-client", "version": "0.1"}})
        self.notify("notifications/initialized")
        return res

    def close(self) -> None:
        self.proc.stdin.close()
        self.proc.terminate()

# —— 自测：用一个最小内置 server 验证握手 + 发现 ——
SERVER = (
    "import sys, json\n"
    "for line in sys.stdin:\n"
    "    req = json.loads(line); m = req.get('method')\n"
    "    if m == 'initialize': out = {'protocolVersion': '2025-06-18', 'capabilities': {'tools': {}}, 'serverInfo': {'name': 's', 'version': '0.1'}}\n"
    "    elif m == 'tools/list': out = {'tools': [{'name': 'ping', 'description': 'ping', 'inputSchema': {'type': 'object'}}]}\n"
    "    else: out = {}\n"
    "    if 'id' in req:\n"
    "        sys.stdout.write(json.dumps({'jsonrpc': '2.0', 'id': req['id'], 'result': out}) + chr(10)); sys.stdout.flush()\n"
)
c = StdioClient([sys.executable, "-c", SERVER])
info = c.initialize()
tools = c.request("tools/list")["tools"]
assert info["protocolVersion"] == "2025-06-18"
assert tools[0]["name"] == "ping"
c.close()
print("mcp client ok")
```

## 3. 变体与权衡

| 方式 | 适用 | 复杂度 | 何时不用 |
|---|---|---|---|
| 自己写 stdio client | 学习 / 极简 | 中 | 生产建议用 SDK |
| 官方 SDK client | 生产 | 低 | 需要深度定制时 |
| HTTP 客户端（Streamable HTTP） | 远程 | 中 | 本地进程场景 |

**选择判据**：**stdio 子进程 + 自增 id + 超时 + EOF 检测** 是最小可用集合；生产换成 SDK 但保留超时与重连策略。

## 4. 坑与边界

- ⚠️ **只写连接不写错误处理** —— 施工图常见错误；要处理 JSON-RPC error、`isError: true`、断线、超时。
- ⚠️ **把通知当响应** —— 通知没有 id，不产生响应；等它会把客户端卡死。
- ⚠️ **不发 initialized 通知** —— 部分 server 在收到通知前不服务。
- ⚠️ **tools/list 结果不转 FC schema** —— 发现能力后要接进模型工具列表（集成点）。
- **边界**：超时熔断见 [[03-超时与熔断]]；工具权限（谁能调）归 D6 · 03。

## 5. 面试问答

**Q：MCP Client 要做什么？怎么和 Agent 集成？**

**A**：四步：建立连接（stdio 起子进程或 HTTP 会话）；握手 `initialize` 带上协议版本和 clientInfo，收到 server capabilities 后发 `notifications/initialized`；按 capabilities 调 `tools/list` / `resources/list` / `prompts/list` 发现能力；调用时用 `tools/call` 并处理 JSON-RPC error 与 `isError`。集成点是把 `tools/list` 的 name/description/inputSchema 直接转成模型的 FC schema —— 因为协议本身就是围绕 schema 设计的。工程上还要有自增请求 id、超时、断线检测与重连。

> **追问**：stdio 客户端怎么处理 server 崩溃？
> **A**：读 stdout 拿到 EOF 就要判定连接失效：把该 server 的工具标为不可用、走降级（见 07 · 04），并尝试重启；同时避免对已死管道继续写入。

## 6. 关联卡片

- [[03-写一个MCP-Server]]
- [[02-传输方式-stdio-SSE-StreamableHTTP]]
- [[05-MCP与FC的正交关系]]
- [[03-超时与熔断]]

## 待补 TODO

- [ ] 补 HTTP 客户端（Streamable HTTP）的会话与重试要点
- [ ] 补 SDK client 的 API 对照（标 SDK 版本）
