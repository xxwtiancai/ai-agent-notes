# 会话持久化与事件溯源：replay 与 resume

> **一句话结论**：会话持久化 = **把每一步写成不可变事件**（事件溯源）；**replay** 是重放事件重建状态、**resume** 是从检查点继续；两者配合才能做到「进程挂了能接着干、出错能复盘」。

- **深度**：★★★
- **所属**：[[M07-Harness运行时工程]]
- **依赖**：[[04-上下文管理实现-compaction裁剪注入]]
- **后续**：[[06-权限与安全模型-最小权限沙箱审计]]

---

## 0. 这个问题在问什么

面试官问「会话怎么持久化」「事件溯源怎么做」（安永 / 字节）。
关键区分：**replay（重放）** 与 **resume（续跑）** 是两件事。

## 1. 核心框架

```
事件溯源（Event Sourcing）的最小模型

  ┌──────────────┐  写入   ┌──────────────────┐
  │  Agent 行为   │ ─────▶ │ 事件日志（append-only）│
  └──────────────┘         └────────┬─────────┘
                                    │ 重放
                                    ▼
   replay：从第 0 条事件重放 → 重建状态（用于复盘/审计/复现）
   resume：从最近检查点读状态 → 继续执行（用于断点恢复）

  事件示例：("user_msg", ...) ("llm_response", ...) ("tool_call", ...) ("tool_result", ...)
```

**要点**：

1. **事件日志是 append-only 的** —— 不可改、只追加；状态由重放得到。
2. **replay 与 resume 不同**：replay 从头重放（能复现过程）；resume 从检查点继续（快）。
3. **写日志要「先写后做」或「边做边写」** —— 保证崩溃后能恢复。
4. **事件要带版本** —— schema 会演进（见 M09 / D4 的轨迹 schema）。

## 2. 最小模板

```python
# 事件日志 + replay + resume 的最小实现
import json

class EventLog:
    def __init__(self): self.events = []

    def append(self, kind, payload):
        self.events.append({"kind": kind, "payload": payload})

    def replay(self):
        """从事件重放重建状态"""
        state = {"steps": [], "final": None}
        for e in self.events:
            if e["kind"] == "tool_call":
                state["steps"].append(e["payload"])
            elif e["kind"] == "final":
                state["final"] = e["payload"]
        return state

    def checkpoint(self, n=None):
        return len(self.events) if n is None else n

log = EventLog()
log.append("tool_call", "search(天气)")
log.append("tool_call", "calc(1+1)")
log.append("final", "答案是 42")
print("replay 重建状态:", log.replay())
print("checkpoint 位置:", log.checkpoint())
assert log.replay()["final"] == "答案是 42"
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 只存最终状态 | 短任务 | 不能复盘 | 要审计/回滚 |
| 事件日志 | 生产 | 存储增长 | 极简任务 |
| 事件日志 + 检查点 | 长任务 | 实现复杂 | 短任务 |
| 只做 replay | 复盘 | 不省时 | 要快速恢复 |

**选择判据**：**要审计/回放 → 事件日志；要快速恢复 → 加检查点。**

## 4. 坑与边界

- ⚠️ **把 resume 当 replay** —— replay 是重放，resume 是续跑。
- ⚠️ **事件可改** —— 事件溯源要求不可变（append-only）。
- ⚠️ **没有版本** —— schema 一改就读不了旧日志。
- ⚠️ **恢复时重复副作用** —— 要幂等。
- ⚠️ **只存内存** —— 进程挂就没了。

## 5. 面试问答

**Q：会话怎么持久化？事件溯源与 replay/resume 怎么做？**

**A**：把每一步写成 append-only 事件（用户消息、模型响应、工具调用、工具结果、终止）。事件日志有两个用途：replay 是从头重放事件重建状态（复盘/审计）；resume 是从最近检查点读状态继续跑（断点恢复）。两者配合 —— 日志保证可追溯，检查点保证恢复快。恢复要注意幂等（已完成步骤跳过）。

> **追问**：replay 能复现结果吗？
> **答**：能重放决策链，不能保证复现模型输出的随机性（温度、模型版本变化）。所以 replay 用来「复盘过程」，不是「复现结果」。

## 6. 关联卡片

- [[04-上下文管理实现-compaction裁剪注入]]
- [[03-工具系统与策略管道]]
- [[12-Harness的失败模式与加固清单]]
- 深潜层：[[D2-Harness工程]]（会话与事件溯源）
- 本地资产：`../learning-docs/deepseek-harness/09-会话持久化与事件溯源.md`

## 待补 TODO

- [ ] 补三套 Harness 的事件 Schema 对照
- [ ] 补「检查点」的实现（在哪个事件后存）
- [ ] 补「事件版本化」的实践
