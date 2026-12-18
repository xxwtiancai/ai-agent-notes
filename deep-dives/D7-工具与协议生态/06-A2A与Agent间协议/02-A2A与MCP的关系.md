# A2A与MCP的关系

> **一句话结论**：**MCP 是 Agent ↔ 工具/数据**，**A2A 是 Agent ↔ Agent** —— 一个向下接能力，一个横向做委托；两者**互补、可叠加**：Agent 用 MCP 拿工具，用 A2A 把子任务委托给别的 Agent；**A2A 不取代 MCP**。*（依据：A2A 规范（Google，访问日期 2026-12-18）、MCP 规范 2025-06-18；版本以官网为准）*

- **深度**：★★★（高频）
- **所属**：[[D7-工具与协议生态]] / 06-A2A与Agent间协议
- **依赖**：[[01-A2A是什么与Agent-Card]]
- **后续**：[[03-多Agent通信协议设计]]、[[04-JSON-RPC交互细节]]

---

## 0. 这个问题在问什么

「A2A 和 MCP 是什么关系？是不是以后用 A2A 不用 MCP？」—— 高频题；答案是**不同方向**。

## 1. 核心框架

```
协作图（一个主 Agent 的世界）

          ┌──────── 主 Agent ────────┐
          │  FC / MCP → 工具/数据     │  （向下：能力）
          │  A2A → 子 Agent           │  （横向：委托）
          └───────────┬───────────────┘
                      │ A2A（task）
                 ┌────▼────┐
                 │ 子 Agent │
                 │  MCP ↓   │→ 它自己的工具
                 └─────────┘

  一句话：MCP 让 Agent「有能力」，A2A 让 Agent「有同事」。
```

**两者对照表**

| 维度 | MCP | A2A |
|---|---|---|
| 管什么 | Agent 到工具/资源 | Agent 到 Agent |
| 层级 | 能力接入层 | 协作层 |
| 交互单位 | 工具调用（tools/call） | 任务（task） |
| 发现 | Server 的 tools/list | Agent Card（skills） |
| 状态 | 通常同步请求 | 长任务、有生命周期 |
| 典型用法 | 查订单 / 读文档 / 调 API | 把「退款审核」交给另一个 Agent |
| 何时不用 | 只有一个内置工具 | 没有多个 Agent |

**混淆澄清**

| 说法 | 对不对 | 原因 |
|---|---|---|
| A2A 取代 MCP | ❌ | 方向不同；A2A 不解决工具接入 |
| MCP 也能做 Agent 间协作 | ❌ | MCP 是工具协议，没有任务生命周期语义 |
| A2A 只需要把 MCP 的 server 换个包装 | ❌ | 语义不同：工具是调用，Agent 是委托任务 |
| 可以同时用 | ✅ | 主 Agent 用 MCP 拿工具、用 A2A 派任务 |

## 2. 最小模板

```python
def route(endpoint: str, need: str) -> str:
    if need == "call_tool":
        return "mcp" if endpoint.startswith("mcp://") else "local_tool"
    if need == "delegate_task":
        return "a2a" if endpoint.startswith("a2a://") else "unsupported"
    return "unknown"

assert route("mcp://orders-server", "call_tool") == "mcp"
assert route("a2a://order-agent", "delegate_task") == "a2a"
assert route("a2a://order-agent", "call_tool") == "local_tool"
print(route("mcp://kb-server", "delegate_task"))
```

## 3. 变体与权衡

| 组合 | 能力 | 复杂度 | 何时用 |
|---|---|---|---|
| 只有 MCP | 工具全 | 低 | 单 Agent |
| 只有 A2A | 多 Agent 协作 | 中 | 多组织/多 Agent |
| **MCP + A2A** | 都有 | 中高 | 复杂系统 |
| 自建 HTTP 协议 | 定制 | 最高 | 两者都不满足时 |

**选择判据**：**要「用工具」还是「找同事」？** 用工具 → MCP；把一段工作交给另一个 Agent → A2A。

## 4. 坑与边界

- ⚠️ **说 A2A 取代 MCP** —— 本子域核心禁止项；方向不同。
- ⚠️ **不标规范版本** —— 两个规范的引用都要标版本与访问日期。
- ⚠️ **把 A2A 写成工具调用** —— 它没有 tools/call 语义。
- ⚠️ **忘记两者可以组合** —— 子 Agent 自己也可以用 MCP。
- **边界**：多 Agent 的协作模式 / 拓扑归 D8 · 03；本卡只讲两个协议的关系。

## 5. 面试问答

**Q：A2A 和 MCP 是什么关系？会取代吗？**

**A**：不同方向：MCP 是 Agent 到工具/资源，属于能力接入层；A2A 是 Agent 到 Agent，属于协作层。交互单位也不同 —— MCP 是工具调用（tools/call），A2A 是任务（task），有生命周期和状态。它们互补：主 Agent 可以向下用 MCP 拿工具，横向用 A2A 把子任务委托给另一个 Agent；子 Agent 自己也可以有 MCP。所以说 A2A 取代 MCP 是把「用工具」和「找同事」混为一谈。

> **追问**：什么时候该拆出一个 Agent 用 A2A，而不是暴露成 MCP 工具？
> **A**：看是否需要独立的上下文、权限和生命周期：需要隔离上下文、独立授权、长时间运行或跨组织维护的，做成 Agent 用 A2A 委托；只是「一个动作」的，暴露成 MCP 工具更轻。

## 6. 关联卡片

- [[01-A2A是什么与Agent-Card]]
- [[05-MCP与FC的正交关系]]
- [[03-多Agent通信协议设计]]

## 待补 TODO

- [ ] 核对 A2A 规范版本（计划注释为 v1.0，标来源与日期）
- [ ] 补「同一场景 MCP vs A2A 两种拆法」的对照示例
