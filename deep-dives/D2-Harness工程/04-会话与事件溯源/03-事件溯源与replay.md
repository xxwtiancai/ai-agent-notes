# 事件溯源与 replay

> **一句话结论**：**replay = 从头重放事件重建状态**（用于复盘/审计/复现）；它能**重放决策链**，但**不能复现模型随机性**；replay 要配**幂等**与**副作用隔离**，否则会重复执行写操作。

- **深度**：★★★
- **所属**：[[D2-Harness工程]] / 04-会话与事件溯源
- **依赖**：[[02-事件Schema设计]]
- **后续**：[[04-resume与断点恢复]]

---

## 0. 这个问题在问什么

「replay 怎么工作、有什么用」—— 关键要能说出**能力边界**（不能复现模型随机性）。

## 1. 核心框架

```
replay 的流程与边界

  事件流 ──▶ 从 seq 0 顺序重放 ──▶ 重建 state ──▶ 用于：复盘 / 审计 / 复现决策链

  能：重放决策链（每步调了什么、看到什么、怎么选）
  不能：复现模型的随机输出（温度/模型版本变了结果不同）
  不能：重放副作用（发邮件/扣款）→ 重放时副作用要「假执行」或跳过
```

**要点**：

1. **replay 时副作用要隔离** —— 重放不是重做，写操作要用 mock 或跳过。
2. **要能重放到任意时间点** —— 支持「回放前 5 步看当时的状态」。
3. **要配幂等** —— 重放/重试不会重复副作用。

## 2. 最小模板

```python
LOG = [
    {"seq": 1, "type": "user_msg", "p": "查天气"},
    {"seq": 2, "type": "tool_call", "p": {"tool": "weather"}},
    {"seq": 3, "type": "final", "p": "晴"},
]

def replay(events, until=10, dry_run=True):
    state, actions = {"outputs": []}, []
    for e in events:
        if e["seq"] > until: break
        if e["type"] == "tool_call":
            if dry_run: actions.append(("dry", e["p"]["tool"]))       # 副作用隔离
            else: actions.append(("real", e["p"]["tool"]))
        if e["type"] == "final": state["outputs"].append(e["p"])
    return state, actions

print(replay(LOG, until=2))
assert replay(LOG, until=2)[0]["outputs"] == []
```

## 3. 变体与权衡

| 变体 | 适用 | 代价 | 何时不用 |
|---|---|---|---|
| 只 replay 读 | 审计 | — | 要重做写 |
| replay + dry-run | 复盘 | 要标注副作用 | — |
| replay 真执行 | 重试 | 必须幂等 | 非幂等工具 |

**选择判据**：**replay 默认 dry-run；真执行必须幂等。**

## 4. 坑与边界

- ⚠️ **承诺 replay 能复现结果** —— 只能重放决策链。
- ⚠️ **replay 时真执行副作用** —— 重复发邮件。
- ⚠️ **事件不自包含** —— 重建不了。

## 5. 面试问答

**Q：事件溯源和 replay 怎么做？能复现结果吗？**

**A**：replay 是从 seq 0 顺序重放事件重建状态 —— 用于复盘/审计/复现决策链。**不能复现模型的随机输出**（温度/模型版本变了）；重放副作用要隔离（dry-run 或跳过）。

> **追问**：replay 和 resume 什么区别？
> **答**：replay 从头重放；resume 从检查点继续（更快）。生产常用两者配合。

## 6. 关联卡片

- [[02-事件Schema设计]]
- [[04-resume与断点恢复]]
- 入门版：[[05-会话持久化与事件溯源-replay-resume]]

## 待补 TODO

- [ ] 补「重放到任意时间点」的实现
- [ ] 补副作用隔离的机制
