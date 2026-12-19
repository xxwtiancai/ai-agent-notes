# A2A是什么与Agent-Card

> **一句话结论**：A2A（Agent-to-Agent）是**让一个 Agent 发现并委托另一个 Agent 做任务的协议** —— 核心是 **Agent Card（能力名片）** + 任务交互；Agent Card 声明「我是谁、能做什么、怎么连、怎么鉴权」，对方据此决定要不要把任务交给它。*（依据：A2A 规范（Google 发起，访问日期 2026-12-18）；具体版本与字段以官方规范原文为准）*

- **深度**：★★
- **所属**：[[D7-工具与协议生态]] / 06-A2A与Agent间协议
- **依赖**：[[05-MCP与FC的正交关系]]
- **后续**：[[02-A2A与MCP的关系]]、[[03-多Agent通信协议设计]]

---

## 0. 这个问题在问什么

「A2A 是什么？Agent Card 里放什么？」—— 要能讲**定义 + 字段表 + 发现机制**。

## 1. 核心框架

```
A2A 的两块积木

  ① Agent Card（能力名片）：公开的元数据，别人靠它发现你
       位置：约定路径（约定路径 /.well-known/agent-card.json，以规范版本为准）
       内容：身份 / 地址 / 能力（skills）/ 输入输出模式 / 鉴权要求

  ② 任务交互：客户端 Agent 发任务 → 远端 Agent 执行 → 返回结果
       以「任务（task）」为中心，而不是一次请求-响应
```

**Agent Card 字段表**

| 字段（意） | 作用 | 示例 | 备注 |
|---|---|---|---|
| 名称 / 描述 | 我是谁 | `订单助手` | 可发现性 |
| 服务地址（url） | 怎么连 | `https://…/a2a` | 端点 |
| 版本 | 协议/能力版本 | `1.0` | 兼容性 |
| 能力声明（capabilities） | 支持流式 / 推送等 | `streaming: true` | 决定交互方式 |
| 技能（skills） | 能做什么 | `[查订单, 退款审核]` | 类似 tools 列表 |
| 输入 / 输出模式 | 文本 / 文件 / 结构化 | `text/plain` | 多模态 |
| 鉴权方案 | 怎么认证 | `bearer` | 与 D6 对齐 |
| 提供方 | 谁维护 | `order-team` | 可追责 |

> ⚠️ 字段名与路径在各版本规范里可能不同，**引用时必须标规范版本与访问日期**；上表为语义级整理，精确拼写以规范原文为准。

## 2. 最小模板

```python
# Agent Card 的语义模型（字段名与拼写以规范原文为准）
CARD = {
    "name": "order-agent",
    "description": "处理订单查询与退款审核",
    "url": "https://orders.example.com/a2a",
    "version": "1.0.0",
    "capabilities": {"streaming": True, "push_notifications": False},
    "skills": [
        {"id": "query_order", "name": "查订单", "description": "按订单号或手机号查订单"},
        {"id": "refund_review", "name": "退款审核", "description": "审核退款申请"},
    ],
    "default_input_modes": ["text/plain"],
    "auth": {"scheme": "bearer"},
}

def can_handle(card: dict, skill_id: str) -> bool:
    return any(s["id"] == skill_id for s in card.get("skills", []))

assert can_handle(CARD, "refund_review") is True
assert can_handle(CARD, "restart_service") is False
assert CARD["url"].startswith("https://")
print(len(CARD["skills"]), "skills")
```

## 3. 变体与权衡

| 发现方式 | 成本 | 适用 | 何时不用 |
|---|---|---|---|
| 静态 Agent Card（约定路径） | 低 | 公开服务、跨组织 | 内部服务可走注册中心 |
| 注册中心 / 目录 | 中 | 企业内部多 Agent | 只有 2–3 个 Agent |
| 配置写死 | 最低 | 固定调用关系 | 动态发现场景 |

**选择判据**：**跨组织 / 发现需求 → Agent Card；内部固定协作 → 注册中心或配置即可。**

## 4. 坑与边界

- ⚠️ **不标规范版本** —— 本子域核心禁止项；每条 A2A 引用都要标版本与访问日期。
- ⚠️ **把 A2A 和 MCP 混为一谈** —— A2A 是 Agent 间，MCP 是 Agent 到工具（见 [[02-A2A与MCP的关系]]）。
- ⚠️ **把 Agent Card 当权限** —— 声明能力 ≠ 授权；鉴权与授权归 D6 · 03。
- ⚠️ **越界写多 Agent 协作模式** —— 协作拓扑归 D8 · 03。
- **边界**：协作模式归 D8；A2A 的传输与交互见 [[04-JSON-RPC交互细节]]。

## 5. 面试问答

**Q：A2A 是什么？Agent Card 里有什么？**

**A**：A2A 是 Agent 之间的协议，解决「发现另一个 Agent 并把任务委托给它」。核心是两块：Agent Card 是能力名片 —— 名称、描述、服务地址、版本、能力声明（是否支持流式/推送）、skills 列表、输入输出模式、鉴权方案，放在约定路径供发现；另一块是任务交互，以 task 为中心而不是一次请求-响应。引用要标规范版本和访问日期。注意 A2A 与 MCP 不是替代关系：MCP 管 Agent 到工具，A2A 管 Agent 到 Agent。

> **追问**：Agent Card 里为什么要有鉴权声明？
> **A**：因为能力公开、调用也要能过鉴权 —— 对方需要知道怎么认证（Bearer / OAuth 等）；但声明不等于授权，具体谁能调用哪个 skill 仍由权限模型决定（D6 · 03）。

## 6. 关联卡片

- [[02-A2A与MCP的关系]]
- [[03-多Agent通信协议设计]]
- [[06-任务生命周期与结果回收]]

## 待补 TODO

- [ ] 核对 A2A 规范版本号、Agent Card 精确字段名与发现路径（标来源与日期）
- [ ] 补一个真实的 Agent Card 示例（脱敏）
