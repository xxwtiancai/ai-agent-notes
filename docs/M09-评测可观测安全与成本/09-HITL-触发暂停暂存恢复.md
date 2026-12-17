# HITL：触发、暂停、暂存、恢复

> **一句话结论**：HITL（human-in-the-loop）= **在关键点停下来等人类决定，状态挂起保存，人给了输入再从断点恢复**；四件事：触发条件、暂停（挂起状态）、暂存（checkpoint）、恢复（幂等）。

- **深度**：★★
- **所属**：[[M09-评测可观测安全与成本]]
- **依赖**：[[08-沙箱机制与执行隔离]]
- **后续**：[[10-成本管控-模型路由缓存预算护栏]]

---

## 0. 这个问题在问什么

面试官问「HITL 触发时 Loop 处于什么状态？怎么暂停、暂存、恢复」（蔚来）。
关键：**挂起的是状态，不是进程；恢复要幂等**。

## 1. 核心框架

```
HITL 的四步

  ① 触发     什么情况需要人？高危操作 / 低置信度 / 越权边缘 / 用户要求
  ② 暂停     把状态存成 checkpoint，图/循环挂起（不是退出）
  ③ 暂存     记录「在等什么、等谁、超时怎么办」
  ④ 恢复     人给了结果 → 从 checkpoint 继续（幂等：不重复副作用）
```

**触发条件表（示例）**：

| 触发 | 例子 | 处理 |
|---|---|---|
| 高危操作 | 退款 / 删除 / 重启 | 必须审批 |
| 低置信度 | 模型自评 < 阈值 | 建议人工 |
| 越权边缘 | 参数超范围 | 拒绝 + 升级 |
| 用户要求 | 「先给我看」 | 暂停 |

**要点**：

1. **暂停 = checkpoint + 挂起** —— 没有持久化的状态就挂不起（见 M07 的 05）。
2. **暂存要记「在等什么」** —— 等审批还是等信息；超时怎么处理。
3. **恢复要幂等** —— 审批节点不能重复执行副作用。
4. **要有超时默认值** —— 没人批怎么办（超时拒绝 / 升级 / 通知）。

## 2. 最小模板

```python
# HITL 四步的最小实现
from dataclasses import dataclass, field

@dataclass
class Pending:
    action: str
    payload: dict
    timeout_s: int = 300
    expires: bool = True             # 超时默认拒绝

def need_approval(action, payload):
    return action in {"refund", "delete", "restart"} or payload.get("amount", 0) > 1000

def run(action, payload, approve_fn, state):
    if need_approval(action, payload):
        state["pending"] = Pending(action, payload)          # ② 暂停 + ③ 暂存
        decision = approve_fn(state["pending"])              # 等待人工
        if not decision:
            return {"status": "rejected", "action": action}
        state["approved"] = True
    return {"status": "executed", "action": action}          # ④ 恢复（幂等）

st = {}
print(run("refund", {"amount": 5000}, lambda p: True, st))
print(run("search", {"q": "x"}, lambda p: True, st))
assert run("delete", {}, lambda p: False, {})["status"] == "rejected"
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 弹窗确认 | 简单操作 | 不能挂起恢复 | 长任务 |
| 状态挂起 + 恢复 | 生产 | 要持久化 | 即时确认 |
| 超时默认拒绝 | 审批 | 可能误拒 | 关键操作 |
| 自动 + 抽样人工 | 高频低危 | 有漏检 | 高危 |

**选择判据**：**高危必须人工；长任务必须能挂起 + 恢复；要有超时默认。**

## 4. 坑与边界

- ⚠️ **弹窗当 HITL** —— 不能挂起恢复。
- ⚠️ **恢复重复副作用** —— 审批节点要幂等。
- ⚠️ **没有超时** —— 永远挂着。
- ⚠️ **审批疲劳** —— 什么都审批等于没审批。

## 5. 面试问答

**Q：HITL 触发时 Loop 处于什么状态？怎么暂停、暂存、恢复？（蔚来）**

**A**：挂起态 —— 在审批节点把状态存成 checkpoint 并暂停（不是退出）；暂存要记「等什么、等谁、超时怎么办」；人给决定后从 checkpoint 恢复，且恢复要幂等（不重复副作用）。触发条件：高危操作、低置信度、越权边缘、用户要求。要有超时默认值。

> **追问**：怎么防审批疲劳？
> **答**：分级 —— 高危必须审，中危抽样，低危自动；并给「一次批准同类操作」的批量授权（带时限）。

## 6. 关联卡片

- [[03-LangGraph的HITL与interrupt机制]]
- [[05-会话持久化与事件溯源-replay-resume]]
- 深潜层：[[D6-安全与权限]]（审批流与 HITL）

## 待补 TODO

- [ ] 补审批超时的策略
- [ ] 补审批疲劳的缓解
- [ ] 补一个 HITL 的状态机图
