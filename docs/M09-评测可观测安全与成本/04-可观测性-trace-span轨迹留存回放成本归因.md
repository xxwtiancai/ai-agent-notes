# 可观测性：trace、span、轨迹留存、回放、成本归因

> **一句话结论**：**没有 trace 就没有调试** —— event / span / trace 三层记录轨迹，全量留存（失败案例稀缺），脱敏在采集侧，回放能重放决策链但不能复现随机性；成本要按任务/用户/版本归因。

- **深度**：★★★
- **所属**：[[M09-评测可观测安全与成本]]
- **依赖**：[[03-公开基准与四个系统性陷阱]]
- **后续**：[[05-失败分类学-五类定位法]]

---

## 0. 这个问题在问什么

面试官问「如何建立 Agent 的可观测性（轨迹留存、指标、回放）」（通义）。
核心：**Agent 的 bug 藏在轨迹里，不在最终输出里**。

## 1. 核心框架

```
三层模型

  Trace   一次完整任务（端到端）
    └─ Span  一段有耗时的操作（一次模型调用 / 一次工具执行）
         └─ Event  原子记录（工具调用、状态变更、错误）

必须做的四件事：
  ① 全量留存（失败案例稀缺，抽样最容易丢的就是它）
  ② 脱敏在采集侧（先存后脱敏 = 已经泄露）
  ③ trace_id 贯穿全链
  ④ 成本归因（按任务 / 用户 / 版本 / 模块）
```

**要点**：

1. **trace / span / event 三层各有用途** —— trace 端到端调试，span 性能与成本，event 审计与回放。
2. **全量留存** —— 失败样本稀少；抽样等于丢证据。
3. **脱敏在采集侧** —— 敏感数据一旦落盘就追不回。
4. **回放能重放决策链** —— 不能复现模型随机性。
5. **成本归因四维** —— 不然不知道钱花在哪。

## 2. 最小模板

```python
# trace / span / event 三层的最小实现
import time

class Tracer:
    def __init__(self): self.traces = {}
    def start_trace(self, tid): self.traces[tid] = {"spans": [], "events": []}
    def span(self, tid, name, fn):
        t0 = time.time(); out = fn(); dt = time.time() - t0
        self.traces[tid]["spans"].append({"name": name, "耗时": round(dt, 3)})
        return out
    def event(self, tid, kind, payload): self.traces[tid]["events"].append({"kind": kind, "payload": payload})

# 自测：span 有返回值与耗时，event 挂到同一条 trace 上
tr = Tracer()
tr.start_trace("t1")
assert tr.span("t1", "llm", lambda: 42) == 42
tr.event("t1", "cache", {"hit": True})
assert tr.traces["t1"]["spans"][0]["name"] == "llm" and tr.traces["t1"]["spans"][0]["耗时"] >= 0
assert tr.traces["t1"]["events"][0]["kind"] == "cache"
```

（上面是示意骨架；完整可运行版见 `code/M09/tracing.py`。）

```python
# 成本归因（四维）
def cost_by(records, key):
    out = {}
    for r in records:
        out[r[key]] = out.get(r[key], 0) + r["cost"]
    return out

records = [{"task": "t1", "user": "u1", "cost": 0.1}, {"task": "t1", "user": "u2", "cost": 0.2}]
print("按任务:", cost_by(records, "task"))
print("按用户:", cost_by(records, "user"))
assert cost_by(records, "task")["t1"] == 0.30000000000000004 or abs(cost_by(records, "task")["t1"] - 0.3) < 1e-9
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 只记最终输出 | 简单 | 查不到根因 | 生产 |
| 全量轨迹 | 生产 | 存储成本 | — |
| 抽样留存 | 极大量 | 丢失败案例 | 失败敏感 |
| 平台（Langfuse 等） | 快速 | 依赖外部 | 要自建 |

**选择判据**：**全量留存 + 采集侧脱敏 + trace_id 贯穿；成本四维归因。**

## 4. 坑与边界

- ⚠️ **只记最终输出** —— bug 藏在中间步骤。
- ⚠️ **抽样留存** —— 丢失败案例。
- ⚠️ **脱敏在存储侧** —— 已泄露。
- ⚠️ **承诺回放能复现结果** —— 只能重放决策链。

## 5. 面试问答

**Q：如何建立 Agent 的可观测性？（通义）**

**A**：三层模型：trace（一次任务）→ span（一次模型/工具调用）→ event（原子记录）。四件事：全量留存轨迹（失败案例稀缺）；脱敏在采集侧；trace_id 贯穿全链；成本归因按任务/用户/版本四维。回放能重放决策链，但不能复现模型随机性。

> **追问**：线上 Agent 一直调工具不返回结果怎么 Debug？
> **答**：看 trace：它调的是什么工具、参数变没变、返回变没变。参数不变返回不变 → 重复调用型死循环；工具在变但返回没新信息 → 停滞型；返回有变化但不推进 → 终止条件/提示词问题。

## 6. 关联卡片

- [[05-失败分类学-五类定位法]]
- [[11-生产四类典型故障与三层解决]]
- 深潜层：[[D4-可观测性]]（可观测性的深水区）
- 关联实验：`code/M09/tracing.py`

## 待补 TODO

- [ ] 补 trace Schema 的最小字段清单
- [ ] 补脱敏规则
- [ ] 补 Langfuse 的对比（标版本）
