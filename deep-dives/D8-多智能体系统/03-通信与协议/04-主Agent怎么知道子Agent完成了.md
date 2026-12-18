# 主Agent怎么知道子Agent完成了

> **一句话结论**：完成信号有**三种机制**：**回调（push）/ 轮询（pull）/ 事件（订阅）** —— 选哪种看延迟要求与基础设施；必须处理**超时（没等到怎么办）/ 部分完成（做了一半）/ 静默失败（进程死了没回）**；与 D2 · 04 的事件日志对齐。

- **深度**：★★★
- **所属**：[[D8-多智能体系统]] / 03-通信与协议
- **依赖**：[[03-用Markdown文件传递任务的问题]]
- **后续**：[[05-子任务结果回收]]、[[06-通信失败的兜底机制]]

---

## 0. 这个问题在问什么

「怎么知道子 Agent 做完了？」—— 面经 7.6；不能只说回调。

## 1. 核心框架

```
三种完成信号机制

  回调（push）   子 Agent 完成后主动通知主 Agent（webhook / 消息）
                优点：低延迟；缺点：回调地址与安全、可能丢失
  轮询（pull）   主 Agent 定时查任务状态
                优点：简单可靠；缺点：延迟、空轮询成本
  事件（订阅）   任务状态变更发事件，主 Agent 订阅
                优点：解耦；缺点：需要事件总线

  三种机制共同要处理的「没有完成信号」情况：
    超时       deadline 到了还没完成 → 标超时 + 换路 / 上报
    部分完成   做了一半（能回部分结果吗？）→ 明确「部分结果」标记
    静默失败   进程挂了，永远不会有信号 → 需要心跳 / 租约（lease）
```

**机制对照表**

| 机制 | 延迟 | 可靠 | 复杂度 | 适用 |
|---|---|---|---|---|
| 回调 | 低 | 中（可能丢） | 中（回调鉴权） | 有时效要求 |
| 轮询 | 中 | 高 | 低 | 简单可靠优先 |
| 事件订阅 | 低 | 高 | 高（总线） | 多上层订阅 |
| 同步等待 | 最低 | 低（断连即丢） | 低 | 秒级短任务 |

**「没信号」三种情况的处理**

| 情况 | 判断 | 处理 |
|---|---|---|
| 超时 | now > deadline 且无完成 | 标超时；重试 / 换路 / 上报 |
| 部分完成 | 状态 partial | 标记 `partial: true`，按需回收部分结果 |
| 静默失败 | 心跳停止 / 租约过期 | 重新派发（幂等键防重复） |

## 2. 最小模板

```python
from enum import Enum

class Status(Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    PARTIAL = "partial"
    FAILED = "failed"
    TIMEOUT = "timeout"

def check_completion(task: dict, now: float, heartbeat_interval: int = 10) -> Status:
    if task.get("done"):
        return Status.DONE
    if now > task["deadline"]:
        return Status.TIMEOUT
    if task.get("last_heartbeat") is not None and now - task["last_heartbeat"] > heartbeat_interval * 3:
        return Status.FAILED              # 静默失败：心跳停了
    if task.get("partial"):
        return Status.PARTIAL
    return Status.RUNNING

t = {"deadline": 100, "last_heartbeat": 90}
assert check_completion(t, now=95) is Status.RUNNING
assert check_completion(t, now=101) is Status.TIMEOUT
assert check_completion({"deadline": 100, "last_heartbeat": 50}, now=95) is Status.FAILED
assert check_completion({"deadline": 100, "done": True}, now=95) is Status.DONE
print(check_completion({**t, "partial": True}, now=95))
```

## 3. 变体与权衡

| 方案 | 延迟 | 成本 | 何时用 |
|---|---|---|---|
| 回调为主 + 兜底轮询 | 低 | 中 | 推荐：两者结合 |
| 纯轮询（带退避） | 中 | 低 | 没回调基建时 |
| 事件总线 | 低 | 中高 | 多订阅者 / 长任务 |
| 同步等待 | 最低 | 低 | 秒级内任务 |

**选择判据**：**「回调丢了会怎样？」** —— 不能接受，就用「回调 + 定期对账/轮询」双保险。

## 4. 坑与边界

- ⚠️ **只讲回调** —— 施工图常见错误；三种机制 + 兜底都要讲。
- ⚠️ **没有超时处理** —— 永远等下去 = 悬挂。
- ⚠️ **没有心跳 / 租约** —— 子 Agent 静默死了永远没信号。
- ⚠️ **把部分完成当完成** —— 结果不完整却当完整用（要标记 `partial`）。
- **边界**：事件日志 / 生命周期归 D2 · 04；任务状态机语义见 D7 · 06（A2A 的任务生命周期）；幂等键见 D7 · 07。

## 5. 面试问答

**Q：主 Agent 怎么知道子 Agent 完成了？**

**A**：三种机制：回调（push）、轮询（pull）、事件订阅；选哪种看延迟与基建 —— 回调低延迟但可能丢，轮询可靠但延迟，实践中常用「回调 + 兜底轮询」。更关键的是处理「没有完成信号」的三种情况：超时（deadline 到了标 timeout，换路或上报）、部分完成（标 partial，别当完整结果用）、静默失败（心跳 / 租约过期 → 重新派发，用幂等键防重复执行）。

> **追问**：为什么不只用回调？
> **A**：回调本身会丢、会重复、要处理回调地址鉴权；而且子 Agent 进程挂掉时不会有任何回调。所以要有定期对账或轮询兜底，以及心跳判定静默失败。

## 6. 关联卡片

- [[02-独立JSON消息异步通信]]
- [[05-子任务结果回收]]
- [[06-通信失败的兜底机制]]

## 待补 TODO

- [ ] 补「心跳 / 租约」的最小实现（租约续期 + 过期重派）
- [ ] 补与 D2 · 04 事件日志的字段对齐
