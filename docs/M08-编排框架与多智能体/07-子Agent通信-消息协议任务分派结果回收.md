# 子 Agent 通信：消息协议、任务分派、结果回收

> **一句话结论**：子 Agent 之间的通信要设计三件事：**消息协议**（结构化、带错误语义）、**任务分派**（谁给谁派什么）、**结果回收**（只回收结论 + 依据）；**通信失败必须有兜底**（重试 / 降级 / 上报）。

- **深度**：★★★
- **所属**：[[M08-编排框架与多智能体]]
- **依赖**：[[06-多Agent五种模式与选型]]
- **后续**：[[08-上下文权限存储三层隔离]]

---

## 0. 这个问题在问什么

面试官问「子 Agent 之间如何交互通信」「结果怎么回收」（美团 / 快手 / 蔚来）。
考点：**别把通信设计成「自然语言聊天」** —— 要结构化、可失败、可回收。

## 1. 核心框架

```
通信的三件事

  ① 消息协议    任务消息 / 结果消息 的 schema（带 id、状态、错误语义）
  ② 任务分派    主 Agent 拆任务 → 指定 worker → 等待
  ③ 结果回收    只回收结论 + 依据 + 置信度（不是全量过程）

  失败兜底：
    超时 → 重试 / 换 worker / 上报
    错误 → 降级 / 跳过 / 告知
    部分成功 → 标记部分完成
```

**要点**：

1. **消息要结构化**（id / 状态 / payload / error），不要靠自然语言。
2. **要有超时与失败语义** —— 通信会失败、worker 会挂。
3. **回收只给结论 + 依据** —— 不要把过程塞回主上下文。
4. **要能取消** —— 用户中断要能传到子 Agent。

## 2. 最小模板

```python
# 结构化消息 + 分派 + 回收 + 失败兜底
from dataclasses import dataclass, field

@dataclass
class TaskMsg:
    task_id: str
    goal: str
    status: str = "pending"          # pending / running / done / failed

@dataclass
class ResultMsg:
    task_id: str
    conclusion: str = ""
    evidence: list = field(default_factory=list)
    error: str = ""

def dispatch(worker, task: TaskMsg) -> ResultMsg:
    try:
        r = worker(task.goal)
        return ResultMsg(task.task_id, conclusion=r["conclusion"], evidence=r.get("evidence", []))
    except Exception as e:           # 失败兜底
        return ResultMsg(task.task_id, error=str(e))

r = dispatch(lambda g: {"conclusion": "完成", "evidence": ["源 A"]}, TaskMsg("t1", "调研"))
print(r)
assert r.conclusion == "完成" and r.evidence == ["源 A"]
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 同步调用 | 简单 | 会阻塞 | 长任务 |
| 异步消息（JSON） | 生产 | 要处理顺序与失败 | 简单场景 |
| 共享存储 | 大结果 | 一致性问题 | 小结果 |
| 自然语言对话 | 研究 | 不可靠 | 生产 |

**选择判据**：**生产用结构化消息 + 超时 + 失败兜底；别用自然语言当协议。**

## 4. 坑与边界

- ⚠️ **自然语言当协议** —— 不可解析、不可靠。
- ⚠️ **回收全量过程** —— 主上下文爆。
- ⚠️ **无超时** —— 一个 worker 挂了全等。
- ⚠️ **无失败语义** —— 分不清「失败」和「空结果」。

## 5. 面试问答

**Q：子 Agent 之间怎么通信？结果怎么回收？**

**A**：结构化消息协议（id/状态/payload/error）+ 超时 + 失败兜底（重试/换 worker/上报）；结果只回收「结论 + 依据 + 置信度」，不回传过程（否则主上下文爆）。异步场景用 JSON 消息，要么带顺序保证要么允许乱序但有 id 对齐。

> **追问**：A2A 和这个什么关系？
> **答**：A2A 是标准化的 Agent 间协议（Agent Card + 任务生命周期），见 M03 的 11；这里是应用层怎么设计消息。

## 6. 关联卡片

- [[06-多Agent五种模式与选型]]
- [[08-上下文权限存储三层隔离]]
- [[11-A2A与Agent间协议]]
- 深潜层：[[D8-多智能体系统]]（通信与协议）

## 待补 TODO

- [ ] 补消息 schema 的字段定义
- [ ] 补异步通信的顺序保证
- [ ] 补「取消」的传播机制
