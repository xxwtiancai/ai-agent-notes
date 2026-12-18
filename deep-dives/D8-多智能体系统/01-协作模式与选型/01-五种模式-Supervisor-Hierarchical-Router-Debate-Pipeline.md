# 五种模式-Supervisor-Hierarchical-Router-Debate-Pipeline

> **一句话结论**：多 Agent 的**五种基本模式**：**Supervisor（主管调度）**、**Hierarchical（层级）**、**Router（路由分派）**、**Debate（辩论收敛）**、**Pipeline（流水线）** —— 每种都有**失败模式与「何时不用」**；面试要能说清「**为什么用这个不用那个**」，不是只讲优点。

- **深度**：★★★
- **所属**：[[D8-多智能体系统]] / 01-协作模式与选型
- **依赖**：[[M08-编排框架与多智能体]]
- **后续**：[[02-何时不该用多Agent-三条否定判据]]、[[03-模式选型决策树]]

---

## 0. 这个问题在问什么

「多 Agent 有哪些模式？各自什么时候用、什么时候会坏？」—— 核心在于**失败模式**。

## 1. 核心框架

```
五种模式（通信图）

  Supervisor   主 ──派──▶ 子1 子2 子3  ──回──▶ 主（汇总）
               中心化、主控一切        失败：主成为瓶颈 / 汇总丢信息
  Hierarchical 主 ─▶ 中 ─▶ 子           失败：层数多、延迟叠加、层级错传
  Router       入口 ─路由─▶ 专 Agent     失败：路由错 → 后面全错
  Debate       A ⇄ B（多轮互评）→ 结论   失败：不收敛、成本高
  Pipeline     阶段1 → 阶段2 → 阶段3      失败：单点失败、前序错误传到底
```

**五种模式对照表**

| 模式 | 机制 | 适用 | 代价 | 失败模式 | 何时不用 |
|---|---|---|---|---|---|
| Supervisor | 主管分解并分派，汇总 | 子任务异构、需统一调度 | 主管上下文负担 | 主管过载、汇总失真 | 子任务无依赖且顺序确定 |
| Hierarchical | 多级主管 | 超大任务、组织映射 | 多跳延迟、层数成本 | 层级错传、深层延迟 | 任务规模小 |
| Router | 单次路由到专 Agent | 意图清晰、专家型分工 | 路由错误代价大 | 选错 Agent | 需要多步协作 |
| Debate | 多轮互评收敛 | 有争议/需稳健答案 | token 成倍 | 不收敛、被强势者带偏 | 有明确正确答案 |
| Pipeline | 固定阶段串行 | 步骤确定、可分工 | 灵活性低 | 阶段1错配全程 | 步骤不确定 |

## 2. 最小模板

```python
def run_supervisor(task: str, split, run_sub, merge) -> str:
    subs = split(task)
    outs = [run_sub(s, task) for s in subs]
    return merge(outs)

def run_router(task: str, agents: dict, classify) -> str:
    name = classify(task)
    if name not in agents:
        return "fallback"                 # 路由失败要有兜底
    return agents[name](task)

def run_pipeline(task: str, stages: list) -> str:
    out = task
    for st in stages:
        out = st(out)
    return out

def run_debate(task: str, a, b, rounds: int = 2) -> str:
    x, y = a(task), b(task)
    for _ in range(rounds):
        if x == y:
            return x
        x, y = a((task, y)), b((task, x))  # 相互质询后修订
    return f"未收敛:{x}|{y}"               # 必须说明未收敛

assert run_pipeline("x", [str.upper, lambda s: s + "!"]) == "X!"
assert run_router("hello", {"greet": lambda t: "hi"}, lambda t: "unknown") == "fallback"
assert run_debate("q", lambda t: "A", lambda t: "B", rounds=1).startswith("未收敛")
print("patterns ok")
```

## 3. 变体与权衡

| 真实系统 | 常用组合 | 为什么 | 何时不用 |
|---|---|---|---|
| 代码生成 | Supervisor + Pipeline + Debate（审查） | 分工 + 审查 | 简单补全 |
| 客服 | Router + Skill/工具 | 单步路由便宜 | 多轮问题处理 |
| 研究型任务 | Supervisor + 并行子 Agent | 并行探索 | 上下文不能拆时 |
| 质量控制 | Pipeline + Debate | 生成 + 互审 | 时效要求高 |

**选择判据**：**「要单步选专家（Router）/ 多步协作（Supervisor）/ 固定阶段（Pipeline）/ 质量博弈（Debate）/ 大规模分层（Hierarchical）」**。

## 4. 坑与边界

- ⚠️ **只讲优势不讲失败模式** —— 施工图常见错误；每种模式必须有「失败模式」列。
- ⚠️ **为多而多** —— 见 [[02-何时不该用多Agent-三条否定判据]]。
- ⚠️ **Router 没有兜底** —— 选错就直接失败。
- ⚠️ **Debate 没有终止条件** —— 成本爆炸（见 05 子域 03 卡）。
- **边界**：编排框架 API 见入门版 M08；A2A 协议归 D7 · 06；运行时归 D2。

## 5. 面试问答

**Q：多 Agent 有哪几种协作模式？各自的问题是什么？**

**A**：五种：Supervisor 主管调度 —— 失败在主管过载与汇总失真；Hierarchical 多级主管 —— 层数多、延迟叠加、层级错传；Router 路由到专家 —— 路由错则全错；Debate 辩论 —— 不收敛且成本成倍；Pipeline 流水线 —— 前序错误传到底。选择看任务形态：单步选专家用 Router，多步协作用 Supervisor，步骤确定用 Pipeline，需要质量博弈才用 Debate。每种都有「何时不用」，例如 Debate 不适合有明确正确答案的任务。

> **追问**：企业里最常用的是哪种？
> **A**：Supervisor + Pipeline 的组合最多 —— 一个主管做分解与汇总，子任务内部按固定阶段跑；纯粹 Debate 实际很少，因为成本和收敛问题。

## 6. 关联卡片

- [[02-何时不该用多Agent-三条否定判据]]
- [[03-模式选型决策树]]
- [[04-中心化vs去中心化调度]]
- 入门版：[[06-多Agent五种模式与选型]]

## 待补 TODO

- [ ] 补五种模式的失败模式量化数据（自研实验）
- [ ] 补 Anthropic / CrewAI / AutoGen 文档中模式对照（标版本与日期）
