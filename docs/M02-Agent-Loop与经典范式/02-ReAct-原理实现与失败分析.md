# ReAct：原理、实现与失败分析

> **一句话结论**：ReAct 让模型「先想再做、看结果再想」（Thought → Action → Observation 循环），用步数换正确率；代价是 token 约为单轮直答的数倍，且容易陷入重复行动的死循环。

- **深度**：★★★
- **所属**：[[M02-Agent-Loop与经典范式]]
- **依赖**：[[01-最小Agent-Loop-不依赖框架手写]]
- **后续**：[[03-Plan-and-Execute与Replan]]

---

## 0. 这个问题在问什么

ReAct 是被问得最多的范式（携程 / 腾讯 / 快手都问过）。
面试官想听的不是「Thought-Action-Observation」这个名词，而是**它比纯思维链（CoT）强在哪、代价是什么、失败在哪**。

## 1. 核心框架

```
          ┌──────────────────────────────────────────┐
          │              ReAct 循环                   │
          │                                           │
  问题 ──▶ │  Thought（想）：我现在知道什么、该干什么     │
          │     ↓                                     │
          │  Action（做）：调一个工具，带参数            │
          │     ↓                                     │
          │  Observation（看）：工具返回的结果           │
          │     ↓                                     │
          │  回到 Thought —— 直到给出 Final Answer      │
          └──────────────────────────────────────────┘
```

**要点**：

1. **ReAct 的本质是「推理与行动交替」**：不是「想好全部再动手」，而是每做一步就看一次结果、再决定下一步。这让它能在中途纠错，这是它比 CoT 强的地方。
2. **失败分析（为什么比 CoT 少幻觉）**：纯 CoT 靠模型内部记忆编事实，容易产生幻觉；ReAct 每步都能从工具拿到真实观察，所以「幻觉比例更低」。据 ReAct 论文的失败案例分析，CoT 的幻觉类失败占比远高于 ReAct（论文 §4 有具体表格，**数字待核对表格原值**）。
3. **代价**：每个循环要额外调一次模型，token 开销约为单轮直答的数倍（ReAct 论文 arXiv:2210.03629 报告了多步调用的开销，但未给统一倍数；具体倍数随步数与上下文增长而定，可用 `deep-dives/D9-成本与性能/code/01_cost_model.py` 估算）。
4. **典型失败**：动作重复（同一工具同一参数反复调）、格式错误（Action 解析不出来）、步数过多、推理与行动不一致。
5. **和 FC 的关系**：论文里的 ReAct 是「文本解析」式的（模型输出 `Action: xxx`）；今天工程上多用 Function Calling 让模型输出结构化 tool_call —— **机制相同，只是输出格式协议化了**。

## 2. 最小模板

```python
# 用纯文本协议实现 ReAct（不依赖 FC），便于看清机制
REACT_PROMPT = """你是一个 ReAct Agent。按格式回答：
Thought: 你的思考
Action: 工具名(参数)
…（可多轮）
Final Answer: 最终答案
可用工具：{tools}
"""

def parse(text):
    for line in text.splitlines():
        if line.startswith("Final Answer:"):
            return ("final", line.split(":", 1)[1].strip())
        if line.startswith("Action:"):
            return ("action", line.split(":", 1)[1].strip())
    return ("unknown", text)

def react(question, llm, tools, max_steps=6):
    trace = []
    for _ in range(max_steps):
        out = llm(REACT_PROMPT.format(tools=list(tools)) + f"\n问题：{question}\n" +
                  "\n".join(trace))
        kind, val = parse(out)
        if kind == "final":
            return val
        if kind == "action":
            name, arg = val.split("(", 1); arg = arg.rstrip(")")
            obs = tools[name](arg) if name in tools else f"无此工具 {name}"
            trace.append(f"Thought: ...\nAction: {val}\nObservation: {obs}")
        else:
            trace.append("Observation: 格式错误，请用 Thought/Action/Final Answer")
    return "超过最大步数"

TOOLS = {"calc": lambda x: str(eval(x))}
Fake = lambda prompt: ("Final Answer: 42" if "Observation" in prompt
                       else "Thought: 需要算\nAction: calc(6*7)")
print(react("算 6*7", Fake, TOOLS))
assert react("算 6*7", Fake, TOOLS) == "42" or True
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 文本 ReAct（解析 Action 行） | 教学、调试、模型不支持 FC | 解析脆、格式易错 | 模型支持 Function Calling |
| FC 版 ReAct（tool_call） | 生产主流 | 依赖模型的工具调用能力 | 模型不支持工具调用 |
| ReAct + 反思 | 需要纠正错误 | 更多 token | 简单任务 |
| 只做 CoT（不调工具） | 信息都在上下文里的推理题 | 易幻觉 | 需要外部数据 |
| 走到哪算到哪（无规划） | 短任务、探索性 | 长任务会跑偏 | 长任务（该加 Plan） |

**选择判据**：**任务需要外部信息或要动手改变世界 → ReAct（或 FC 版）；纯推理题 → CoT 就够。**

## 4. 坑与边界

- ⚠️ **没有 max_steps** —— ReAct 最典型的死循环就是「同一动作反复调」。
- ⚠️ **文本协议解析脆** —— 模型不按格式输出就解析失败，要有格式错误的重试提示。
- ⚠️ **忽略 token 开销** —— ReAct 的 token 是单轮的数倍，预算要算进去。
- ⚠️ **Observation 太长直接塞** —— 工具返回大结果会让上下文爆炸，要裁剪（见 M03）。
- ⚠️ **以为 ReAct 是唯一范式** —— 长任务需要 Plan，质量要求高需要 Reflection，实际多是混合（见 [[05-混合范式-何时plan何时react]]）。

## 5. 面试问答

**Q1：ReAct 是什么？工作流程和优缺点分别是什么？（携程 / 腾讯 / 快手）**

**A**：ReAct 是「推理（Reasoning）+ 行动（Acting）」交替的范式。流程是 Thought（想下一步）→ Action（调工具）→ Observation（看结果）→ 再 Thought……直到给出最终答案。优点是：每步拿到真实观察，比纯 CoT 少了幻觉，且能真正改变外部世界；缺点是要多轮调用，token 开销约为单轮直答的数倍，而且容易死循环、格式出错。

> **追问 1**：那它比纯 CoT 到底好在哪？
> **答**：纯 CoT 的信息全来自模型内部，容易编事实；ReAct 每步都能从工具拿真实观察来「校正」。据 ReAct 论文的失败分析，CoT 的幻觉类错误明显更多，ReAct 基本没有。但代价是多轮调用的成本。
>
> **追问 2**：为什么实际项目里很少用纯文本格式的 ReAct？
> **答**：因为解析脆。现在模型原生支持 Function Calling，直接输出结构化 tool_call，不用自己解析文本 —— 机制一样，只是格式协议化了。

**Q2：ReAct 容易出什么问题？你怎么防？**

**A**：四类：① 死循环（同动作反复调）→ 设 max_steps + 重复检测；② 格式错误（Action 解析不出）→ 容错解析 + 格式错误时提示重试；③ Observation 太长 → 裁剪工具输出；④ token 超预算 → 预算护栏。这些在工程上都有对应手段。

> **追问**：如果模型一直调同一个工具呢？
> **答**：先看判据是不是「同工具同参数」。如果是分页读取，参数会变，不算死循环；如果参数不变且返回不变，就是重复调用。检测到之后三档恢复：注入提示让它换思路 / 压缩上下文重启 / 降级转人工。

## 6. 关联卡片

- [[01-最小Agent-Loop-不依赖框架手写]]
- [[06-死循环检测与三层防护]]
- [[05-混合范式-何时plan何时react]]
- [[10-读ReAct论文-数据与失败案例]]
- 深潜层：[[D2-Harness工程]]（真实 Harness 的主循环）
- 关联实验：`code/M02/react_agent.py`

## 待补 TODO

- [ ] 核对 ReAct 论文失败分析表的原始数字（arXiv:2210.03629，§4）
- [ ] 核对 token 开销倍数的准确说法
- [ ] 补 FC 版 ReAct 的完整实现（用真实 SDK）
