# 子Agent交互协议设计

> **一句话结论**：子 Agent 交互协议要定**六要素**：**消息格式 / 任务语义 / 错误语义 / 超时 / 幂等 / 版本** —— 设计原则是**结构化、可校验、可观测、可回退**；**A2A 的协议细节归 D7 · 06**，本卡只讲**设计原则与要素**。

- **深度**：★★★
- **所属**：[[D8-多智能体系统]] / 03-通信与协议
- **依赖**：[[08-任务拆分阶段的错误传播]]
- **后续**：[[02-独立JSON消息异步通信]]、[[04-主Agent怎么知道子Agent完成了]]

---

## 0. 这个问题在问什么

「想让主 Agent 和子 Agent 通信，协议该设计成什么样？」—— 讲要素与原则，不抄 A2A 的细节。

## 1. 核心框架

```
六要素（缺一件都在真实协作里出问题）

  ① 消息格式   结构化的消息体（角色 / 内容 / 附件 / 元信息）
  ② 任务语义   task_id、目标、输入、验收标准、依赖、优先级
  ③ 错误语义   区分：协议错误 / 业务失败 / 超时 / 取消（上层动作不同）
  ④ 超时       发送方与执行方都设；超时后的状态要确定
  ⑤ 幂等       task_id 作为幂等键；重发不重复执行
  ⑥ 版本       schema 版本字段；不兼容变更要能识别

  设计四原则
    结构化（可程序化校验）· 可观测（带 trace_id）· 可回退（状态机）· 最小（不传无关字段）
```

**要素设计表**

| 要素 | 必填字段示例 | 常见错误 |
|---|---|---|
| 消息格式 | `task_id`, `from`, `to`, `content`, `trace_id` | 用自由文本代替结构 |
| 任务语义 | `goal`, `input`, `acceptance` | 没有验收标准 |
| 错误语义 | `error_type`（retryable / fatal / rejected） | 把业务失败当协议错误 |
| 超时 | `deadline` | 只有一端设超时 |
| 幂等 | `task_id` 作幂等键 | 重复派发执行两次 |
| 版本 | `schema_version` | 升级后旧 agent 解析失败 |

## 2. 最小模板

```python
def make_msg(task_id: str, sender: str, receiver: str, goal: str,
             acceptance: str, trace_id: str, schema_version: str = "1.0") -> dict:
    msg = {"schema_version": schema_version, "task_id": task_id,
           "from": sender, "to": receiver,
           "content": {"goal": goal, "acceptance": acceptance},
           "trace_id": trace_id}
    return msg

def validate_msg(m: dict) -> list[str]:
    errs = []
    for k in ("schema_version", "task_id", "from", "to", "content", "trace_id"):
        if not m.get(k):
            errs.append(f"缺少 {k}")
    c = m.get("content", {})
    if not c.get("goal") or not c.get("acceptance"):
        errs.append("content 缺 goal 或 acceptance")
    return errs

m = make_msg("t1", "orchestrator", "refund-agent", "审核退款", "返回{通过,理由}", "trace-9")
assert validate_msg(m) == []
assert validate_msg({**m, "content": {"goal": "审核退款"}}) == ["content 缺 goal 或 acceptance"]
print(validate_msg(m))
```

## 3. 变体与权衡

| 方式 | 结构 | 成本 | 何时用 |
|---|---|---|---|
| 结构化 JSON 消息 | 强 | 低 | 推荐默认 |
| JSON-RPC 风格（method/params） | 强 | 中 | 需要多方法语义（A2A 类） |
| Markdown 文件 | 弱 | 低 | 只读资料传递，不作任务 |
| 自然语言消息 | 无 | 最低 | 实验原型 |

**选择判据**：**「子任务要能验收、能重试、能追溯吗？」** —— 三个都是，就必须用结构化消息。

## 4. 坑与边界

- ⚠️ **与 D7 · 06 重复** —— A2A 的协议/传输细节归 D7；本卡只讲六要素与**原则**。
- ⚠️ **没有验收标准** —— 子 Agent 不知道交什么，主 Agent 不知道好不好。
- ⚠️ **错误不分类型** —— 上层不知道该重试还是放弃。
- ⚠️ **没有 version** —— 协议升级时老 Agent 静默失败。
- **边界**：A2A 细节见 [[08-A2A细节见D7]]；JSON 消息异步设计见 [[02-独立JSON消息异步通信]]。

## 5. 面试问答

**Q：子 Agent 之间的交互协议该怎么设计？**

**A**：定六个要素：消息格式（结构化、带 task_id 与 trace_id）、任务语义（目标、输入、**验收标准**、依赖）、错误语义（区分协议错误 / 业务失败 / 超时 / 取消）、超时、幂等（task_id 作幂等键）、版本号（schema_version）。四个原则：结构化可校验、可观测带 trace、状态机可回退、最小字段。A2A 已经把传输和发现标准化了，但即使不用 A2A，这六要素也一个都不能少。

> **追问**：为什么验收标准必须写进消息？
> **A**：不然子 Agent 不知道做到什么程度算完，主 Agent 也没法机械校验结果；没有验收标准的结果只能靠人判断，多 Agent 很快就变成互相扯皮。

## 6. 关联卡片

- [[02-独立JSON消息异步通信]]
- [[04-主Agent怎么知道子Agent完成了]]
- [[06-通信失败的兜底机制]]
- [[08-A2A细节见D7]]

## 待补 TODO

- [ ] 补消息 schema 的完整字段表（可复用的模板）
- [ ] 补版本兼容策略：minor/major 如何协商
