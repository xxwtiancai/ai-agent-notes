# A2A 与 Agent 间协议

> **一句话结论**：A2A 是「Agent 与 Agent 之间怎么互相发现、派活、收结果」的开放协议（Agent Card + 任务生命周期）；它和 MCP 是两件事 —— **MCP 管 Agent 接工具，A2A 管 Agent 之间协作**。

- **深度**：◆
- **所属**：[[M03-工具调用协议与Skills]]
- **依赖**：[[05-MCP原理-三种原语与传输]]
- **后续**：[[12-代码沙箱与计算机使用]]

---

## 0. 这个问题在问什么

面试官问「A2A 和 MCP 是什么关系」「多 Agent 之间的通信协议应该怎么设计」（阿里千问 / 字节）。
答错重灾区：说「A2A 取代 MCP」，或者把 A2A 说成「另一个工具调用协议」。

## 1. 核心框架

```
A2A 的三块积木

  ① Agent Card     「我是谁、我能做什么」—— 能力发现（名字/技能/接口地址）
  ② Task            「派活」—— 一个任务有生命周期：提交 → 进行中 → 完成/失败
  ③ Message/Artifact 「聊什么、交什么」—— 消息流 + 交付物
```

**A2A vs MCP（必须能一句话说清）**：

| | MCP | A2A |
|---|---|---|
| 解决什么 | Agent ↔ 工具/数据 | Agent ↔ Agent |
| 方向 | 调用方调外部能力 | 平级协作、派活 |
| 核心概念 | tools / resources / prompts | Agent Card / Task / Message |
| 关系 | 正交，可同时用 | 正交，可同时用 |

**要点**：

1. **A2A 不是「工具协议」** —— 它描述的是「一个 Agent 怎么向另一个 Agent 派任务」。
2. **Agent Card 是发现机制** —— 有点像服务的「能力清单」，让调用方知道对方能干什么。
3. **任务有生命周期** —— 提交、进行中、完成/失败，要有状态和结果回收（对应 M02 的循环）。
4. **没有 A2A 之前怎么做** —— 靠 FC 分发（把另一个 Agent 当工具）、共享内存、消息队列。A2A 是把这些「统一」了。

## 2. 最小模板

```python
# A2A 的最小抽象：Agent Card + 任务派发 + 结果回收
from dataclasses import dataclass, field

@dataclass
class AgentCard:
    name: str
    skills: list[str]
    endpoint: str

@dataclass
class Task:
    task_id: str
    goal: str
    status: str = "submitted"          # submitted → working → completed / failed
    result: str = ""
    history: list[str] = field(default_factory=list)

def dispatch(card, task, handler):
    """把任务派给一个 Agent，并按生命周期推进"""
    task.status = "working"; task.history.append("dispatched")
    try:
        task.result = handler(task.goal)
        task.status = "completed"
    except Exception as e:
        task.status = "failed"; task.result = str(e)
    return task

card = AgentCard("researcher", ["search", "summarize"], "http://agent/research")
t = dispatch(card, Task("t1", "调研某主题"), lambda g: f"{g} 的结论")
print(t.status, t.result)
assert t.status == "completed"
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 不用 A2A，FC 分发 | 简单多 Agent | 协议不统一、难跨组织 | 需要跨团队/跨厂商协作 |
| A2A 协议 | 跨组织、跨厂商 Agent 协作 | 要发现与鉴权 | 单机内部 |
| 消息队列 / 共享内存 | 内部多 Agent | 弱耦合但不标准 | 要对外互通 |

**选择判据**：**内部多 Agent 可以用简单消息，对外协作才需要 A2A**；不要为了「标准」而上。

## 4. 坑与边界

- ⚠️ **说 A2A 取代 MCP** —— 两个不同层面：一个接工具，一个连 Agent。
- ⚠️ **不标规范版本** —— A2A 规范在演进，引用要标版本与访问日期。
- ⚠️ **忽略任务生命周期与失败语义** —— 只「派出去」不管失败/超时。
- ⚠️ **不设计权限** —— 跨 Agent 派活要能问「这个 Agent 有权限做这个吗」（见 M09）。

## 5. 面试问答

**Q：A2A 和 MCP 是什么关系？（阿里千问 / 字节）多 Agent 之间的通信协议应该怎么设计？**

**A**：两者互补、正交：MCP 管「Agent 接工具/数据」，A2A 管「Agent 之间互相派活与协作」。A2A 的核心是 Agent Card（能力发现）+ Task（任务生命周期：提交→进行中→完成/失败）+ Message/Artifact（消息与交付物）。多 Agent 通信协议我会设计三件事：消息格式（结构化、带错误语义）、任务生命周期（含超时和失败）、权限（谁能给谁派什么活）。

> **追问**：没有 A2A 之前多 Agent 怎么协同？
> **答**：靠 Function Calling 分发（把另一个 Agent 当工具调）、或者共享内存/消息队列。A2A 只是把这些标准化了。

## 6. 关联卡片

- [[05-MCP原理-三种原语与传输]]
- [[08-FC-MCP-Skill-Subagent四者边界]]
- 深潜层：[[D7-工具与协议生态]]（A2A 协议细节）
- 深潜层：[[D8-多智能体系统]]（多 Agent 协作模式）

## 待补 TODO

- [ ] 补 A2A 规范版本号与 Agent Card 字段（需查规范原文）
- [ ] 补 A2A 的交互细节（JSON-RPC 消息类型）
- [ ] 补「任务生命周期」的状态图
