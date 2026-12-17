# Plan-and-Execute 与 Replan

> **一句话结论**：Plan-and-Execute 先出完整计划再逐步执行，适合长流程、步骤可预先想清的任务；它的命门是「计划错了」，所以必须有 Replan —— 而 Replan 需要一个「监管者」来判断何时该重来。

- **深度**：★
- **所属**：[[M02-Agent-Loop与经典范式]]
- **依赖**：[[02-ReAct-原理实现与失败分析]]
- **后续**：[[05-混合范式-何时plan何时react]]

---

## 0. 这个问题在问什么

面试官问「ReAct 和 Plan-Execute 的区别」，还会追一句「Plan-Execute 为什么需要一个监管 Agent」。
这题考的是：**你有没有想过「计划一旦错了怎么办」**。

## 1. 核心框架

```
Plan-and-Execute 的控制流

          ┌─────────────┐
  目标 ──▶│  Planner     │ 一次性（或分阶段）出完整计划：[步骤1, 步骤2, 步骤3…]
          └──────┬──────┘
                 ▼
          ┌─────────────┐      ┌─────────────┐
          │  Executor   │ ───▶ │  监管者      │ 判定：按计划走？改计划？重新规划？
          │ 逐步执行     │      │ (Replan 判定)│
          └─────────────┘      └──────┬──────┘
                                      │ 需要重规划
                                      └──▶ 回到 Planner（Replan）
```

**要点**：

1. **和 ReAct 的分工**：ReAct 是「走一步看一步」；Plan-Execute 是「先想好全部，再按图施工」。**长流程**（多文件重构、报告生成）用 Plan 更稳，**探索性**任务（故障排查）用 ReAct 更灵活。
2. **Replan 的触发条件**：执行结果与计划假设不符（比如预期存在的文件不存在）、连续失败、目标变了、新信息推翻了原计划。
3. **为什么需要一个「监管 Agent」**：因为**执行者天然倾向于「照计划硬走」** —— 它没有全局视角判断「这条路还对不对」。监管者的职责就是「看执行结果 → 判断计划是否还成立 → 决定继续 / 改计划 / 重规划」。没有它，计划一错就一路错到底。
4. **和 Plan-and-Solve 的关系**：Plan-and-Solve 是「先写计划再解」的提示技巧；Plan-and-Execute 是把它工程化成「规划器 + 执行器 + 监管」的架构。

## 2. 最小模板

```python
# Plan -> Execute -> 监管判定 -> 必要时 Replan
def plan_execute(goal, planner, executor, judge, max_replan=2):
    plan = planner(goal)                      # [步骤1, 步骤2, ...]
    results = []
    for _ in range(max_replan + 1):
        for step in plan:
            r = executor(step, context=results)   # 执行一步，带上之前的观察
            results.append(r)
            verdict = judge(goal, step, r, plan)  # 监管：这步结果还符合预期吗？
            if verdict == "replan":
                plan = planner(goal, feedback=results)   # 重规划
                break
        else:
            return results                     # 全部步骤跑完
    return results

# 自测：用可预测的假实现跑一遍，验证会触发一次 Replan
calls = {"planner": 0}
def fake_planner(goal, feedback=None):
    calls["planner"] += 1
    return ["打开文件", "改代码", "跑测试"] if not feedback else ["换一个文件改", "跑测试"]
def fake_executor(step, context): return f"{step}: ok" if step != "打开文件" else "文件不存在"
def fake_judge(goal, step, r, plan): return "replan" if "不存在" in r else "ok"

out = plan_execute("修 bug", fake_planner, fake_executor, fake_judge)
print("触发 planner 次数:", calls["planner"])   # → 2（原计划 + 重规划一次）
assert calls["planner"] == 2
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 纯 Plan-Execute（无 Replan） | 步骤完全确定、低风险 | 计划错了只能硬走完 | 任何会出错的任务 |
| Plan + 监管式 Replan | 长流程、会出错 | 多一个判断环节 | 极短任务 |
| 分阶段规划（每阶段后才重规划） | 长任务、阶段性 | 规划频率低 | 需要即时反馈的任务 |
| 混合（Plan 定方向 + ReAct 执行每一步） | 大多数真实长任务 | 架构更复杂 | 简单任务 |

**选择判据**：**「步骤能不能事先想清」** —— 能想清用 Plan；想不清但能边走边看用 ReAct；两者都有用混合。

## 4. 坑与边界

- ⚠️ **没有 Replan** —— 计划一错就一路错到底，这是 Plan-Execute 最大的风险。
- ⚠️ **Replan 太频繁** —— 每步都重新规划等于退化成 ReAct，还多花了规划的 token。
- ⚠️ **计划太细或太粗** —— 太细则每步都在做琐事，太粗则执行器无从下手。
- ⚠️ **监管者没有明确判据** —— 「感觉不对」不是判据，要给出可判定的条件（结果与假设不符 / 连续失败 / 目标变化）。
- ⚠️ **忽略「计划会过时」** —— 长任务中环境在变，一开始的计划可能已经不对了。

## 5. 面试问答

**Q1：ReAct 和 Plan-Execute 的区别是什么？分别适用于哪些场景？（美团 / 小红书）**

**A**：ReAct 是「走一步看一步」，每步拿观察再决定下一步 —— 灵活、适合探索性任务（比如排查故障）；Plan-and-Execute 是先出完整计划，再按计划逐步执行 —— 稳、适合长流程任务（多文件重构、报告生成）。区别在于**控制权**：ReAct 的「下一步」由模型实时决定；Plan-Execute 的「下一步」在计划里定好了。实际项目常常混合：Plan 定大方向，每步用 ReAct 执行。

> **追问 1**：Plan-Execute 有什么风险？
> **答**：计划本身可能错。一旦错了又没机制纠正，就会一路错到底。所以需要监管和 Replan。
>
> **追问 2**：Replan 会不会太贵？
> **答**：会。所以一般用触发条件控制频率：结果与假设不符、连续失败、目标变化才重规划；而不是每步都重规划。

**Q2：Plan-Execute-Replan 为什么需要一个监管 Agent？**

**A**：因为执行者只会「照计划执行」，看不到全局。计划对不对、要不要改，需要一个独立的角色来判断 —— 它看执行结果、对照原计划的假设，决定「继续 / 改计划 / 重规划」。这个角色就是监管者。没有它，系统就没有「发现计划错了」的能力。

> **追问**：那监管者自己也会看错怎么办？
> **答**：所以要给监管者可判定的判据（不是「感觉不对」），并且给它兜底：比如监管者要求重规划次数有上限，超过就转人工。

## 6. 关联卡片

- [[02-ReAct-原理实现与失败分析]]
- [[05-混合范式-何时plan何时react]]
- [[06-死循环检测与三层防护]]
- 深潜层：[[D2-Harness工程]]（长任务的主循环）
- 深潜层：[[D3-评测体系]]（两者谁更好，用数据说话）

## 待补 TODO

- [ ] 补 Plan-and-Solve 论文要点（arXiv:2305.04091）
- [ ] 补「混合范式」的具体实现示例
- [ ] 补 Replan 触发条件的完整清单
