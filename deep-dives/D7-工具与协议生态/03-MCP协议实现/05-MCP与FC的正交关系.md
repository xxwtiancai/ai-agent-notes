# MCP与FC的正交关系

> **一句话结论**：**FC 是「模型怎么表达调用意图」；MCP 是「工具怎么被标准化地发现与接入」** —— 两者**正交、不互相替代**：FC 决定「说什么」，MCP 决定「工具从哪来、怎么连」；典型协作是 **MCP 暴露 tools/list → 客户端转成 FC schema → 模型输出 tool_call → 客户端经 MCP 转发 tools/call**。

- **深度**：★★★
- **所属**：[[D7-工具与协议生态]] / 03-MCP协议实现
- **依赖**：[[04-写一个MCP-Client]]
- **后续**：[[06-MCP鉴权与OAuth对齐]]、[[02-A2A与MCP的关系]]

---

## 0. 这个问题在问什么

「有了 MCP 还要 FC 吗？MCP 是不是取代 FC？」—— 高频题、被多家问过；答案是**不同层**。

## 1. 核心框架

```
四层关系图

  模型层      FC（Function Calling）    模型输出结构化调用意图
     │                                  ← 决定「要不要调、调什么」
  协议层      MCP                       发现与接入工具（tools/resources/prompts）
     │                                  ← 决定「工具从哪来、怎么连」
  运行时层    执行 / 权限 / 审计        校验参数、判定权限、执行、回灌
     │                                  （D2 · 02 + D6）
  业务层      工具实现                  自己的 API / 数据库 / 脚本

正交性一句话：
  FC  管「意图表达」——没有它，模型无法发起调用
  MCP 管「工具接入」——没有它，工具仍可用，但要自己一个个接
```

**对照表**

| 维度 | FC | MCP |
|---|---|---|
| 层级 | 模型输出侧 | 工具接入侧 |
| 解决的问题 | 模型怎么把「我要调工具」说清楚 | 工具怎么跨进程 / 跨服务标准化暴露 |
| 载体 | 调用意图（name + arguments） | JSON-RPC 方法（tools/list, tools/call…） |
| 必须有吗 | 模型调工具就需要 | 工具多 / 要复用时需要 |
| 何时不用 | 纯对话 / 只用结构化输出 | 只有 1–2 个内置工具时 |

**反例**：说「MCP 取代了 FC」—— MCP 不产出调用意图，最终仍要模型用 FC（或 ReAct 等）表达要调什么。

## 2. 最小模板

```python
# 把 MCP 的 tools/list 转成 FC schema —— 正交协作的接缝
def mcp_to_fc(mcp_tool: dict) -> dict:
    return {"name": mcp_tool["name"],
            "description": mcp_tool["description"],
            "parameters": mcp_tool["inputSchema"]}

mcp_tools = [{"name": "search_orders", "description": "按手机号后四位查订单",
              "inputSchema": {"type": "object", "properties": {"phone_tail": {"type": "string"}}}}]
fc_tools = [mcp_to_fc(t) for t in mcp_tools]
assert fc_tools[0]["parameters"] == mcp_tools[0]["inputSchema"]
print(fc_tools[0]["name"])
```

## 3. 变体与权衡

| 组合 | 说明 | 适用 | 何时不用 |
|---|---|---|---|
| FC + 内置函数 | 最少层 | 2–5 个自制工具 | 工具多、要复用 |
| FC + MCP | 标准化接入 | 多工具 / 第三方 | 极简场景 |
| ReAct 文本 + MCP | 模型不支持 FC 时 | 老模型 | 支持 FC 就别用 |
| MCP 但不经 FC（应用直调） | 应用自己调 tools/call | 不用模型决策的流程 | 需要模型自主选择时 |

**选择判据**：**要模型自主选工具 → 必须 FC（或等价机制）；工具来自外部/多方 → 才需要 MCP。**

## 4. 坑与边界

- ⚠️ **说 MCP 取代了 FC** —— 本子域禁止项；二者不同层。
- ⚠️ **把 MCP 当 FC 用** —— 用它替代模型输出调用意图，做不到。
- ⚠️ **忽略中间运行时层** —— MCP 只传请求，参数校验与权限仍在运行时（D2 / D6）。
- ⚠️ **忘记 MCP 工具的 description / inputSchema 就是 FC schema** —— 两者可映射。
- **边界**：与 A2A 的对照见 [[02-A2A与MCP的关系]]；MCP 权限归 D6 · 03。

## 5. 面试问答

**Q：MCP 和 Function Calling 是什么关系？有了 MCP 还要 FC 吗？**

**A**：正交、不替代。FC 是模型侧的表达机制 —— 模型怎么输出「我要调哪个工具、参数是什么」；MCP 是工具接入的协议 —— 工具怎么标准化地暴露、被发现、被调用。四层看更清楚：模型层 FC 输出意图，协议层 MCP 负责发现与接入，运行时层做校验/权限/审计（D2+D6），业务层是工具实现。典型协作：MCP 的 tools/list 转成 FC schema 给模型，模型输出 tool_call，客户端再用 tools/call 转发。MCP 不会取代 FC，因为它本身不产生调用意图。

> **追问**：那只用一种行不行？
> **A**：可以但不是一回事：只有内部控制工具可以不用 MCP；模型要自主选工具就离不开 FC 这类表达机制。MCP 的价值在「第三方工具接入标准化与复用」，不在「让模型会调工具」。

## 6. 关联卡片

- [[01-三种原语-tools-resources-prompts]]
- [[04-写一个MCP-Client]]
- [[02-A2A与MCP的关系]]
- 入门版：[[05-MCP原理-三种原语与传输]]

## 待补 TODO

- [ ] 补「MCP 工具 description 破折号污染 → 工具投毒」的风险提示（与 07 安全卡联动）
- [ ] 补 MCP 采样（sampling）与 FC 的关系
