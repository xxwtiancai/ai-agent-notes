# Harness 是什么：与框架、运行时的区别

> **一句话结论**：Harness 是「把不可靠的模型输出变成可预期系统行为」的那一层执行壳 —— 主循环、工具系统、上下文管理、会话持久化、权限安全、扩展机制；**它不产生智能，它保证智能能被安全、可控、可恢复地交付**。

- **深度**：★★★
- **所属**：[[M07-Harness运行时工程]]
- **依赖**：[[01-最小Agent-Loop-不依赖框架手写]]
- **后续**：[[02-主循环设计-三套Harness对照]]

---

## 0. 这个问题在问什么

2026 年面试的高频新题：「Prompt / Context / Harness Engineering 三者区别是什么」（钉钉）、
「Harness 做的事 LangChain 一直在做，为什么现在火了」（字节三面）。
答不好会暴露你只会调 API，没想过**系统怎么可靠运行**。

## 1. 核心框架

```
三层工程概念（关注点逐层外扩）

  Prompt Engineering    一句话怎么说          → 文本
  Context Engineering   每轮放什么进窗口       → 信息调度
  Harness Engineering   整个循环怎么可靠跑     → 运行时系统
     ├─ 主循环与终止
     ├─ 工具系统与策略管道
     ├─ 上下文管理（压缩/裁剪/注入）
     ├─ 会话持久化与事件溯源
     ├─ 权限与安全
     └─ 扩展机制
```

**为什么现在才火**：模型能力够了之后，瓶颈从「模型聪不聪明」转到「**怎么让长程自主执行不出事**」——
恢复、审计、越权、预算，这些都是系统问题，不是提示词问题。

**要点**：

1. **Harness ≠ 框架**：框架是「API 封装」（LangChain）；Harness 是「那层执行壳」——它可以是框架提供的，也可以是自研的（如 Claude Code）。
2. **Harness 的产出是「可靠性」**：同样的模型，好的 Harness 能让它稳定、可恢复、可审计。
3. **它包含六个子系统**（见上图），后面 02–08 逐个展开。

## 2. 最小模板

```python
# 用 30 行看懂「Harness 把这几件事包起来了」
class MiniHarness:
    def __init__(self, llm, tools, state):
        self.llm, self.tools, self.state = llm, tools, state

    def run(self, goal, max_steps=8):
        self.state["events"].append(("goal", goal))          # 会话持久化
        for _ in range(max_steps):                            # 主循环与终止
            ctx = self._build_context()                       # 上下文管理
            out = self.llm(ctx, self.tools.schemas())
            if out.is_final:
                self.state["events"].append(("final", out.text))
                return out.text
            self._policy_check(out.tool)                      # 工具系统与策略管道
            obs = self.tools.call(out.tool, out.args)
            self.state["events"].append(("tool", out.tool, obs))
        return "达到最大步数"

    def _build_context(self):
        ev = self.state["events"][-20:]                        # 简单裁剪
        return "目标：" + self.state["goal"] + "\n" + str(ev)

    def _policy_check(self, tool):                             # 权限与安全
        if tool in self.state.get("denied", set()):
            raise PermissionError(tool)
        return True

# 自测：终止与事件落盘；被拒工具抛 PermissionError
class _T:
    def schemas(self): return []
    def call(self, t, a): return "obs"
class _O:
    def __init__(self, final=False): self.is_final, self.text, self.tool, self.args = final, "完成", "search", {}
class _L:
    def __call__(self, ctx, schemas): return _O(final=True)
class _L2:
    def __call__(self, ctx, schemas): return _O(final=False)
st = {"events": [], "goal": "g"}
assert MiniHarness(_L(), _T(), st).run("目标X") == "完成" and st["events"][0] == ("goal", "目标X")
try:
    MiniHarness(_L2(), _T(), {"events": [], "goal": "g", "denied": {"search"}}).run("g")
    raise SystemExit("应抛权限错误")
except PermissionError:
    pass
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 无 Harness（裸循环） | 学习/原型 | 无持久化、无审计 | 生产 |
| 框架自带 Harness | 快速用 | 黑盒、定制受限 | 要深度定制 |
| 自研 Harness | 生产可定制 | 实现成本高 | 简单场景 |
| 托管 Harness | 免运维 | 依赖外部 | 数据敏感 |

**选择判据**：**原型用框架；生产要么用成熟 Harness，要么自研核心的那几块（循环/持久化/权限）。**

## 4. 坑与边界

- ⚠️ **把 Harness 说成「LangChain 换了个名字」** —— 最危险的误解。
- ⚠️ **只讲架构不讲权衡** —— 面试官要听的是取舍。
- ⚠️ **状态只在内存** —— 进程挂就全丢。
- ⚠️ **权限靠提示词** —— 不是 Harness，是许愿。

## 5. 面试问答

**Q1：Prompt / Context / Harness Engineering 三者有什么区别？（钉钉）**

**A**：三层外扩：Prompt Engineering 管「一句话怎么说」；Context Engineering 管「每轮往窗口放什么、放多少、按什么顺序」（动态信息调度）；Harness Engineering 管「整个循环怎么可靠跑」—— 主循环、工具系统与策略管道、上下文管理、会话持久化、权限安全、扩展机制。它们不是替代关系：Prompt 是 Context 的一部分，Context 是 Harness 的一部分。

> **追问**：Harness 和框架（LangChain）什么关系？
> **答**：框架是 API 封装；Harness 是执行壳。LangChain 给的是组件库，Harness 是「解耦、持久化、权限、恢复」这一整套运行时限。可以理解为：Harness 是「生产级的 Agent 运行时」。

**Q2：Harness 做的事 LangChain 一直在做，为什么现在突然火了？（字节三面）**

**A**：因为瓶颈转移了。模型能力够用之后，问题从「模型聪不聪明」变成「怎么让长程自主执行不出事」—— 要解决恢复、审计、越权、预算这些系统问题。这些不是提示词或组件库能解决的，需要一层专门的运行时，所以「Harness」这个概念被单独提出来讨论。

## 6. 关联卡片

- [[02-主循环设计-三套Harness对照]]
- [[10-Harness设计模式12条与权衡清单]]
- [[11-三大Harness对比矩阵]]
- 深潜层：[[D2-Harness工程]]（Harness 工程的深水区）
- 本地资产：`../learning-docs/00-三大Agent平台总览与对比.md`

## 待补 TODO

- [ ] 补 Anthropic《Effective harnesses for long-running agents》的要点
- [ ] 补「Harness 六大子系统」的架构图 SVG
- [ ] 补框架 vs Harness 的对照清单
