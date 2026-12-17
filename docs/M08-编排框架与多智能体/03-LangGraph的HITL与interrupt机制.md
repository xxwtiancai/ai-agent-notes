# LangGraph 的 HITL 与 interrupt 机制

> **一句话结论**：HITL（human-in-the-loop）不是「弹个确认框」—— 它是**状态挂起等待人类输入，批准后再从断点恢复**；LangGraph 用 `interrupt` 让图在执行到某节点时暂停并保存状态，人给了输入再继续。

- **深度**：★★
- **所属**：[[M08-编排框架与多智能体]]
- **依赖**：[[02-LangGraph核心-状态图节点边checkpoint]]
- **后续**：[[04-主流框架定位速查与最小示例]]

---

## 0. 这个问题在问什么

面试官问「HITL 触发时 Loop 处于什么状态？怎么暂停、暂存、恢复」（蔚来）。
核心：**挂起的是状态，不是进程** —— 状态要能存下来，人回来了能接着跑。

## 1. 核心框架

```
HITL 的生命周期

  执行到审批节点
      │
      ▼
  interrupt()  → 保存 checkpoint（状态快照）→ 图「挂起」
      │                                            │
      │                                     等待人类输入
      │                                            │
      ▼                                            ▼
  人工批准 / 修改 / 拒绝  ──▶ 从 checkpoint 恢复 ──▶ 继续执行
```

**要点**：

1. **interrupt 是基于 checkpoint 的** —— 没有持久化的状态快照，就挂不起。
2. **恢复要幂等** —— 审批节点不能重复执行副作用。
3. **审批期间状态是「暂停」而不是「结束」** —— 结构上等价于一个 checkpoint 被冻结。
4. **要有超时与默认值** —— 没人批怎么办（超时拒绝 / 升级）。

## 2. 最小模板

```python
# 用「检查点 + 挂起标志」模拟 interrupt 与恢复
STATE = {"step": 0, "approved": False, "done": False}

def node_plan(s): s["step"] = 1; return s
def node_approve(s):
    if not s["approved"]:            # 没批准 → 挂起（等价于 interrupt）
        return s, "suspended"
    s["step"] = 2; return s, "ok"
def node_run(s): s["done"] = True; return s, "ok"

def run_from(state, start):
    steps = [("plan", node_plan), ("approve", node_approve), ("run", node_run)]
    for name, fn in steps[start:]:
        if name == "plan": state = fn(state)[0] if isinstance(fn(state), tuple) else fn(state)
        else:
            state, status = fn(state)
            if status == "suspended":
                return state, f"挂起在 {name}"     # checkpoint 已保存
    return state, "完成"

st = {"step": 0, "approved": False, "done": False}
st, msg = run_from(st, 0); print(msg)              # 挂起在 approve
st["approved"] = True
st, msg = run_from(st, 1); print(msg)              # 从 approve 恢复 → 完成
assert st["done"] and msg == "完成"
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 弹窗确认（前端） | 简单操作 | 不能暂停恢复 | 长任务 |
| interrupt（状态挂起） | 生产 | 要持久化状态 | 即时确认 |
| 超时自动拒绝 | 审批 | 可能误拒 | 关键操作 |

**选择判据**：**长任务的 HITL 必须用「挂起状态 + 恢复」，不能只靠前端弹窗。**

## 4. 坑与边界

- ⚠️ **把 HITL 当弹窗** —— 没有状态挂起就没有恢复。
- ⚠️ **恢复时重复副作用** —— 审批节点要幂等。
- ⚠️ **没有超时** —— 永远挂着。
- ⚠️ **不标版本** —— LangGraph 的 interrupt API 在演进。

## 5. 面试问答

**Q：HITL 触发时 Loop 处于什么状态？怎么暂停、暂存、恢复？（蔚来）**

**A**：处于「挂起」态 —— 图执行到审批节点时 interrupt，把当前 checkpoint（状态快照）存下来后暂停；人类批准/修改/拒绝后，从那个 checkpoint 恢复继续跑。所以关键前提是状态要能持久化（checkpoint），且恢复要幂等（避免重复副作用）。

> **追问**：审批期间能改状态吗？
> **答**：能 —— 人可以在恢复前修改状态（比如改参数），然后从修改后的状态继续。这就是 human-in-the-loop 的「loop」。

## 6. 关联卡片

- [[02-LangGraph核心-状态图节点边checkpoint]]
- [[05-会话持久化与事件溯源-replay-resume]]
- [[06-权限与安全模型-最小权限沙箱审计]]
- 深潜层：[[D2-Harness工程]]（策略管道与审批）

## 待补 TODO

- [ ] 补 LangGraph interrupt 的实际 API（标版本）
- [ ] 补超时策略的实现
- [ ] 补「恢复幂等」的方案
