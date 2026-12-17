# 多 Agent 五种模式与选型

> **一句话结论**：五种协作模式 —— **Supervisor**（中心调度）、**Hierarchical**（分层）、**Router**（按意图路由）、**Debate**（辩论）、**Pipeline**（流水线）；按「谁决定下一步、并行与否、是否需仲裁」来选。

- **深度**：★★★
- **所属**：[[M08-编排框架与多智能体]]
- **依赖**：[[05-何时不该用多Agent]]
- **后续**：[[07-子Agent通信-消息协议任务分派结果回收]]

---

## 0. 这个问题在问什么

面试官问「多 Agent 协作模式有哪些」「怎么选型」（阿里 / 美团）。
要能给出**五种模式 + 各自的机制/适用/代价/何时不用**。

## 1. 核心框架

```
五种协作模式

  ① Supervisor     主 Agent 分派 → 子 Agent 执行 → 主 Agent 回收     最常用
  ② Hierarchical   主 → 组长 → 组员（多级）                        大规模任务树
  ③ Router         按意图路由给专责 Agent                          分类型请求
  ④ Debate         多个 Agent 各自作答 → 互相批判 → 收敛           需要交叉验证
  ⑤ Pipeline       固定顺序传递（A→B→C）                          流程稳定
```

**对照表**：

| 模式 | 机制 | 适用 | 代价 | 何时不用 |
|---|---|---|---|---|
| Supervisor | 中心调度 | 大多数多 Agent | 主 Agent 瓶颈 | 无中心需求 |
| Hierarchical | 多级分派 | 大型任务树 | 层级多、延迟高 | 小任务 |
| Router | 按意图分发 | 请求类型分明 | 路由错 → 全错 | 类型单一 |
| Debate | 交叉验证 | 判断有歧义 | 成本高、可能不收敛 | 有明确答案 |
| Pipeline | 固定流程 | 步骤稳定 | 不灵活 | 需动态路由 |

**要点**：

1. **Supervisor 最常用** —— 主 Agent 控全局，子 Agent 干活。
2. **Debate 必须设终止条件** —— 否则会吵不完。
3. **Router 要有兜底** —— 路由不到就走默认分支。
4. **Pipeline 本质是 Workflow** —— 只是节点是 Agent。

## 2. 最小模板

```python
# Supervisor 模式的最小实现
def supervisor(task, workers, max_rounds=3):
    plan = ["worker_a"]                      # 主 Agent 决定分派
    results = []
    for w in plan:
        results.append(workers[w](task))      # 子 Agent 执行
    return {"results": results}               # 主 Agent 回收结论

workers = {"worker_a": lambda t: f"A 处理 {t}", "worker_b": lambda t: f"B 处理 {t}"}
print(supervisor("任务1", workers))
assert supervisor("任务1", workers)["results"][0].startswith("A 处理")
```

## 3. 变体与权衡

| 模式 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| Supervisor | 通用 | 单点瓶颈 | — |
| Hierarchical | 大任务树 | 延迟 | 小任务 |
| Router | 请求分型 | 路由错全错 | 类型单一 |
| Debate | 歧义判断 | 成本、不收敛 | 有标准答案 |
| Pipeline | 稳定流程 | 不灵活 | 需动态 |

**选择判据**：**默认 Supervisor；请求分型用 Router；争议用 Debate（带终止条件）；稳定流程用 Pipeline。**

## 4. 坑与边界

- ⚠️ **Router 无兜底** —— 路由错就全错。
- ⚠️ **Debate 无终止条件** —— 吵不完。
- ⚠️ **Hierarchical 层级太深** —— 延迟爆炸。
- ⚠️ **把手写实现换成 import 框架** —— 变成调库（见 D8 要求）。

## 5. 面试问答

**Q：多 Agent 协作模式有哪些？怎么选型？（阿里 / 美团）**

**A**：五种：Supervisor（中心调度，最常用）、Hierarchical（分层多级）、Router（按意图路由）、Debate（多 Agent 交叉验证）、Pipeline（固定流水线）。选型看三点：有没有中心（有→Supervisor）、要不要按类型分派（要→Router）、需不需要仲裁（需→Debate 并设终止条件）、流程是否固定（是→Pipeline）。

> **追问**：Supervisor 的瓶颈是什么？
> **答**：主 Agent 是单点 —— 它要分派、要回收、要汇总，上下文会变长，也容易成为成本瓶颈。所以子 Agent 只回收结论、不回传过程。

## 6. 关联卡片

- [[07-子Agent通信-消息协议任务分派结果回收]]
- [[08-上下文权限存储三层隔离]]
- 深潜层：[[D8-多智能体系统]]（协作模式与选型）

## 待补 TODO

- [ ] 补五种模式的通信图
- [ ] 补 Debate 的收敛条件
- [ ] 补「模式选型决策树」
