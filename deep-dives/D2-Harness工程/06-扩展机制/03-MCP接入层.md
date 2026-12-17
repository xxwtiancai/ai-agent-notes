# MCP 接入层

> **一句话结论**：MCP 接入层是 Harness 里「把外部 MCP Server 的工具接进本地工具表」的那层 —— 要管**连接生命周期**、**工具映射（MCP 工具 → FC schema）**、**权限过滤**、**超时与重连**；协议细节归 D7，这里管**怎么接**。

- **深度**：★★
- **所属**：[[D2-Harness工程]] / 06-扩展机制
- **依赖**：[[02-skill的加载与披露]]
- **后续**：[[04-扩展的权限边界]]

---

## 0. 这个问题在问什么

「MCP 怎么接进 Harness」—— 接入层 = 连接管理 + 工具映射 + 权限 + 容错。

## 1. 核心框架

```
MCP 接入层的四件事

  ① 连接管理   启动时连接 server（stdio/HTTP）→ initialize 握手 → 断电重连
  ② 工具映射   把 MCP 的 tools 转成内部工具表（schema 转换）
  ③ 权限过滤   只暴露该 Agent 允许的 MCP 工具子集
  ④ 容错       超时、重试、server 挂了要隔离（不拖垮主循环）
```

## 2. 最小模板

```python
class MCPAdapter:
    def __init__(self, client): self.client, self.tools = client, {}

    def connect(self):
        info = self.client.initialize()
        for t in self.client.list_tools():
            self.tools[t["name"]] = {"schema": t.get("inputSchema", {}), "source": "mcp"}
        return info

    def call(self, name, args, allowed):
        if name not in self.tools or name not in allowed: return {"error": "not allowed"}
        try: return {"ok": True, "data": self.client.call_tool(name, args)[:200]}
        except Exception as e: return {"error": str(e)}

class FakeClient:
    def initialize(self): return {"protocolVersion": "x"}
    def list_tools(self): return [{"name": "kb_search", "inputSchema": {"q": "str"}}]
    def call_tool(self, n, a): return "结果"

a = MCPAdapter(FakeClient()); a.connect()
print(a.call("kb_search", {"q": "x"}, {"kb_search"}), a.call("kb_search", {}, set()))
assert a.call("kb_search", {}, set())["error"] == "not allowed"
```

## 3. 变体与权衡

| 做法 | 适用 | 代价 | 何时不用 |
|---|---|---|---|
| 直接 import | 本地 | 不标准 | 跨框架 |
| MCP 接入层 | 生产 | 多一跳 | 本地少量 |
| 每次调用前连 | — | 慢 | 不要 |

**选择判据**：**用 MCP 就加接入层；要管连接、映射、权限、容错。**

## 4. 坑与边界

- ⚠️ **不连就已经调** —— 先 initialize。
- ⚠️ **不做权限过滤** —— 全部 MCP 工具都暴露。
- ⚠️ **server 挂了拖垮主循环** —— 要隔离。

## 5. 面试问答

**Q：MCP 接入层怎么做？**

**A**：四件事：连接管理（握手/重连）、工具映射（MCP tools → 内部 schema）、权限过滤（只暴露允许的子集）、容错（超时/重试/隔离）。协议细节归 D7，这里管接。

> **追问**：MCP 工具和本地工具有区别吗？
> **答**：接入后对模型是一样的（都要变 FC schema）；区别在连接、权限、容错要单独处理。

## 6. 关联卡片

- [[02-skill的加载与披露]]
- [[04-扩展的权限边界]]
- 深潜：[[D7-工具与协议生态]]（MCP 协议实现）
- 入门版：[[05-MCP原理-三种原语与传输]]

## 待补 TODO

- [ ] 补重连与断线处理
- [ ] 补 tool schema 转换的映射规则
