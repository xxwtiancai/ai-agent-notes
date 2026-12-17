# LangGraph 核心：状态图、节点、边、checkpoint

> **一句话结论**：LangGraph 把 Agent 流程写成**显式的状态图** —— 节点做计算、边决定流向、状态走全局；**checkpoint 把每一步状态落盘**，所以能做断点恢复、时间旅行、human-in-the-loop。

- **深度**：★★★
- **所属**：[[M08-编排框架与多智能体]]
- **依赖**：[[01-框架选型方法论]]
- **后续**：[[03-LangGraph的HITL与interrupt机制]]

---

## 0. 这个问题在问什么

面试官问「LangGraph 的核心概念」「LangGraph 状态快照怎么实现」（字节 / 快手 / 阿里）。
答「就是流程图」太浅 —— 要说清**状态、节点、边、checkpoint 四件套**。

## 1. 核心框架

```
LangGraph 的四件套

  ① State（状态）     全局共享的字典/对象，节点读它、返回更新
  ② Node（节点）      一个函数：输入 state → 输出 state 更新
  ③ Edge（边）        决定下一个节点；有普通边和「条件边」（按 state 路由）
  ④ Checkpoint        每步后把 state 快照存下来 → 断点恢复 / 回放 / HITL
```

**要点**：

1. **状态是显式的** —— 不像「隐式 messages 列表」，LangGraph 的 state 是你定义的结构。
2. **条件边 = 控制流** —— 模型决定走哪条边（等价于 Agent 的「下一步」）。
3. **checkpoint 是状态快照** —— 用 `thread_id` 定位一条会话；可按时间点恢复（时间旅行）。
4. **它和 Workflow 的区别**：Workflow 路径写死；LangGraph 用条件边把「路由」交给函数（可以是模型调用），所以能表达 Agent 的循环。

## 2. 最小模板

```python
# 用「纯 Python」模拟 LangGraph 的四件套（不依赖库）
class Graph:
    def __init__(self, state): self.state, self.edges, self.ckpts = state, {}, []

    def node(self, name):
        def deco(fn):
            fn.name = name
            return fn
        return deco

    def add_edge(self, src, dst): self.edges[src] = dst

    def run(self, entry, max_steps=5):
        cur = entry
        for _ in range(max_steps):
            fn = getattr(self, f"n_{cur}")
            self.state = fn(self.state)           # 节点：读 state → 更新
            self.ckpts.append(dict(self.state))   # checkpoint
            if self.state.get("done"): return self.state
            cur = self.state.get("next", self.edges.get(cur))
        return self.state

g = Graph({"goal": "查到答案"})
g.n_a = lambda s: {**s, "found": True, "next": "c"}
g.n_c = lambda s: {**s, "done": True}
g.add_edge("a", "c")
print(g.run("a"))
assert g.state["done"] is True and len(g.ckpts) >= 2
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 线性链 | 固定步骤 | 无分支 | 需要路由 |
| 状态图（LangGraph） | 有状态、AI 路由 | 学习成本 | 简单线性 |
| 条件边 + 循环 | Agent 循环 | 要设终止条件 | 无循环需求 |
| checkpoint 持久化 | 生产 | 要存状态 | 短流程 |

**选择判据**：**有分支/循环/需要恢复 → 状态图；简单线性 → 不用框架。**

## 4. 坑与边界

- ⚠️ **把状态图说成「流程图」** —— 关键是「状态」和「checkpoint」。
- ⚠️ **不定义终止条件** —— 循环边会死循环。
- ⚠️ **checkpoint 不持久化** —— 内存里，进程挂就丢。
- ⚠️ **不标版本** —— LangGraph 迭代快，API 行为不同。

## 5. 面试问答

**Q1：LangGraph 的核心概念是什么？**

**A**：四件套：State（全局共享状态，节点读它返回更新）、Node（计算函数）、Edge（决定下一个节点，有普通边和条件边）、Checkpoint（每步状态快照）。它用条件边把路由交给函数，所以能表达 Agent 的循环；checkpoint 让断点恢复、时间旅行、HITL 成为可能。

> **追问 1**：LangGraph 和 LangChain 什么区别？
> **答**：LangChain 是组件库；LangGraph 是有状态图编排 —— 显式节点/边/状态 + checkpoint。生产有状态流程更常用 LangGraph。
>
> **追问 2**：状态快照机制怎么实现？
> **答**：每执行一个节点后把 state 落盘（带 thread_id 和时间点），恢复时按 thread_id 取最近的 checkpoint。

**Q2：LangGraph 适合什么场景？**

**A**：适合有状态、有分支、需要断点恢复或 human-in-the-loop 的 Agent 流程。简单线性流程就不需要它。

## 6. 关联卡片

- [[01-框架选型方法论]]
- [[03-LangGraph的HITL与interrupt机制]]
- [[04-主流框架定位速查与最小示例]]
- 深潜层：[[D2-Harness工程]]（会话与事件溯源）
- 关联实验：`code/M08/langgraph_state.py`

## 待补 TODO

- [ ] 补 LangGraph 版本与官方文档链接
- [ ] 补真实 LangGraph 代码（非模拟）
- [ ] 补 checkpoint 的持久化后端
