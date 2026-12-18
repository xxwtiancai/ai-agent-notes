# 独立JSON消息异步通信

> **一句话结论**：**独立 JSON 消息**把「任务」变成一条**自包含、可异步、可重放**的对象 —— 要有 **schema、异步模型（投递即回执）、顺序保证、至少 3 种失败兜底**；**失败兜底至少 3 种**（落盘补发 / 重试 / 死信 / 人工），**对接 D2 事件日志**。

- **深度**：★★
- **所属**：[[D8-多智能体系统]] / 03-通信与协议
- **依赖**：[[01-子Agent交互协议设计]]
- **后续**：[[03-用Markdown文件传递任务的问题]]、[[06-通信失败的兜底机制]]

---

## 0. 这个问题在问什么

「异步消息通信怎么设计？失败怎么兜底？」—— 面经 7.7；**失败兜底要 ≥3 种**。

## 1. 核心框架

```
独立 JSON 消息异步模型

  发送 → 写入消息通道 / 队列 → 返回 accepted（不等于完成）
                            ↓
                     执行方消费 → 处理 → 写结果/状态 → 通知或可查询

  消息 schema 必含：
    msg_id · task_id · parent_task_id · from · to · type · payload ·
    deadline · schema_version · trace_id · created_at

  顺序保证：同一 task_id 的消息有序（按 task_id 分区），跨 task 不保证
  幂等：msg_id + task_id 去重；重复消费不重复执行
```

**失败兜底 ≥3 种**

| 兜底 | 做法 | 适用 | 代价 |
|---|---|---|---|
| ① 持久化补发 | 消息先落盘 / 进队列，失败可重投 | 进程崩溃 / 断连 | 存储 + 幂等 |
| ② 重试（带幂等） | 临时错误重发，按幂等键去重 | 网络抖动 | 可能重复执行 |
| ③ 死信队列 | 超过重试上限转死信，人工 / 脚本处理 | 永久失败 | 需要运维 |
| ④ 超时回收 | deadline 到了还没结果 → 标超时、换路 / 上报 | 对端卡死 | 需超时探测 |
| ⑤ 状态对账 | 定期对账「派出的任务 vs 有结果的」 | 消息丢失 | 周期性成本 |

## 2. 最小模板

```python
import time, uuid

def make_async_task(from_a: str, to_a: str, kind: str, payload: dict,
                    deadline_s: int = 300) -> dict:
    return {"msg_id": uuid.uuid4().hex[:8], "task_id": uuid.uuid4().hex[:8],
            "from": from_a, "to": to_a, "type": kind, "payload": payload,
            "deadline": time.time() + deadline_s, "schema_version": "1.0"}

def receive(msg: dict, seen: set, now: float) -> str:
    if msg["msg_id"] in seen:
        return "duplicate_ignored"           # 幂等：重复消费不重复执行
    if now > msg["deadline"]:
        return "expired_deadline"            # 超时回收
    seen.add(msg["msg_id"])
    return "accepted"

m = make_async_task("orch", "worker", "query_order", {"order_id": "SO-1"})
seen = set()
assert receive(m, seen, now=m["deadline"] - 1) == "accepted"
assert receive(m, seen, now=m["deadline"] - 1) == "duplicate_ignored"
m2 = make_async_task("orch", "worker", "query_order", {"order_id": "SO-2"}, deadline_s=-1)
assert receive(m2, seen, now=time.time()) == "expired_deadline"
print(m["task_id"])
```

## 3. 变体与权衡

| 机制 | 可靠 | 复杂度 | 何时用 |
|---|---|---|---|
| 队列（有持久化） | 高 | 中 | 生产默认 |
| 直接 HTTP 调 | 低（丢包即丢任务） | 低 | 内网、可丢弃 |
| 事件总线（发布订阅） | 高 | 中高 | 多订阅者 |
| 文件 / 共享 DB 轮询 | 中 | 低 | 极简环境 |

**选择判据**：**任务能不能丢？** —— 不能丢就队列 + 持久化 + 幂等；能丢才用直接调用。

## 4. 坑与边界

- ⚠️ **无失败兜底** —— 施工图常见错误；至少 3 种。
- ⚠️ **把「已投递」当「已完成」** —— accepted ≠ completed；要状态机区分。
- ⚠️ **没有幂等键** —— 重投导致重复执行（与 D7 · 07 的 02 卡一致）。
- ⚠️ **没有顺序语义** —— 同一任务的消息乱序可能逻辑错。
- **边界**：事件日志 / 追溯归 D2 · 04；死信与告警的实现归 D4。

## 5. 面试问答

**Q：多 Agent 之间用独立的 JSON 消息异步通信怎么设计？失败怎么兜底？**

**A**：消息是一条自包含的 JSON：msg_id、task_id、parent_task_id、from/to、type、payload、deadline、schema_version、trace_id；投递返回 accepted 不等于完成，状态用 pending/running/done 表示。顺序按 task_id 分区保证；幂等靠 msg_id + task_id 去重。失败兜底至少五种手段：持久化补发（消息先落盘 / 进队列）、带幂等的重试、死信队列、超时回收（deadline 到点未完成就标超时）、定期对账「派出的 vs 有结果的」。

> **追问**：为什么 accepted 不等于 completed？
> **A**：因为异步通信的投递与执行是两回事：消息可能已投递但执行方还没处理、或处理失败。必须用状态机区分，并靠完成信号（回调 / 轮询 / 事件）确认，见 04 卡。

## 6. 关联卡片

- [[01-子Agent交互协议设计]]
- [[06-通信失败的兜底机制]]
- [[02-重试策略与幂等性]]

## 待补 TODO

- [ ] 补「死信队列」的处理流程
- [ ] 补消息 schema 的字段要求（与 D2 · 04 事件日志对齐）
