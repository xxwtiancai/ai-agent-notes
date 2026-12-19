# 主循环设计：三套 Harness 对照

> **一句话结论**：三套真实 Harness（dsh / opencode / Pi）的主循环都是「组装上下文 → 调模型 → 执行工具 → 回灌观察」的同一套骨架，**差异在于状态存哪、怎么中断、怎么恢复**；看清差异，才能说清「为什么这么设计」。

- **深度**：★★★
- **所属**：[[M07-Harness运行时工程]]
- **依赖**：[[01-Harness是什么-与框架运行时的区别]]
- **后续**：[[03-工具系统与策略管道]]

---

## 0. 这个问题在问什么

面试官问「你了解 Claude Code 的上下文管理吗」「主流开源 Harness 有哪些、有什么区别」（快手 / 蔚来）。
**这是本仓库最强的差异化** —— 本地已有三套源码的精读笔记，别人只能背概念，你能对着源码讲设计。

## 1. 核心框架

```
三套 Harness 的主循环：同一骨架，差异在「状态 / 中断 / 恢复」

           ┌──────────────────────────────────────────────┐
           │        共同骨架（三套都一样）                 │
           │  读状态 → 组装上下文 → 调模型 → 解析动作      │
           │      → 执行工具 → 写回状态 → 判定终止         │
           └──────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
   DeepSeek-Harness        opencode                 Pi
   ────────────────      ────────────────        ────────────────
   内核化（Cordis）        引擎 + 多前端           核心运行时 api/core
   插件化扩展              事件驱动                 单进程 TUI 优先
```

**对照要点（来自本地精读笔记）**：

| 维度 | dsh | opencode | Pi |
|---|---|---|---|
| 落点 | 内核化（Cordis 内核 + 插件） | 引擎 + 多前端 | `pi-agent-core` 运行时 + `pi-coding-agent` |
| 主循环 | 见 `learning-docs/deepseek-harness/06-Agent主循环源码精读.md` | 见 `learning-docs/opencode/04-Agent主循环源码精读.md` | 见 `learning-docs/pi/04-pi-agent-core运行时.md` |
| 状态/事件 | 事件溯源（见 `09-会话持久化与事件溯源.md`） | 会话与持久化（见 `07-会话与持久化.md`） | 会话与持久化（见 `06-会话与持久化.md`） |

**要点**：

1. **三套的骨架一致** —— 都是「读状态 → 组上下文 → 调模型 → 解析动作 → 执行 → 写状态 → 判定」。
2. **差异在工程取舍**：dsh 走内核+插件；opencode 走多前端共享引擎；Pi 走「统一 LLM API + 单进程」。
3. **读源码要读「终止判定」与「状态写入」的位置** —— 那是可靠性的关键。
4. **引用源码要带路径与行号**（本卡先给到笔记路径，行号见 TODO）。

## 2. 最小模板

```python
# 把「三套差异」抽象成三个可配置开关，看清主循环骨架是同一个
def loop(state, llm, tools, *, persist="eventlog", interrupt="checkpoint", max_steps=8):
    for step in range(max_steps):
        ctx = build_context(state)          # ① 组装上下文
        out = llm(ctx, tools.schemas())     # ② 调模型
        if out.is_final:                    # ③ 终止判定
            persist_state(state, persist, ("final", out.text))
            return out.text
        if is_interrupted():                # ④ 中断点（dsh: 事件 / opencode: 会话 / Pi: 运行时）
            return save_checkpoint(state, interrupt)
        obs = tools.call(out.tool, out.args)  # ⑤ 执行工具
        state.events.append(("tool", out.tool, obs))   # ⑥ 写回状态
        persist_state(state, persist, ("step", step))
    return "达到最大步数"

print("三套主循环骨架相同；差异在 persist / interrupt / 状态模型 三处")

# 自测：注入桩件把循环跑通——一次完成、一次走工具再完成
def build_context(s): return "ctx"
def persist_state(*a): pass
def is_interrupted(): return False
def save_checkpoint(*a): return "ckpt"
class _Tools:
    def schemas(self): return []
    def call(self, t, a): return "obs"
class _Out:
    def __init__(self, f): self.is_final, self.text, self.tool, self.args = f, "done", "search", {}
class _LLM:
    def __init__(self, outs): self.outs = outs
    def __call__(self, ctx, sch): return self.outs.pop(0)
class _State:
    def __init__(self): self.events = []
s1 = _State()
assert loop(s1, _LLM([_Out(True)]), _Tools()) == "done"
s2 = _State()
assert loop(s2, _LLM([_Out(False), _Out(True)]), _Tools()) == "done" and s2.events == [("tool", "search", "obs")]
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 单进程循环（Pi 风格） | 本地 TUI 工具 | 多前端难共享 | 要多端 |
| 引擎 + 多前端（opencode 风格） | 要多端共享 | 抽象层多 | 单端 |
| 内核 + 插件（dsh 风格） | 要强扩展 | 复杂度高 | 小而美 |

**选择判据**：**要扩展性 → 内核化；要多端 → 引擎化；要轻快 → 单进程。**

## 4. 坑与边界

- ⚠️ **只背「三套差不多」** —— 面试官要听差异与理由。
- ⚠️ **引用源码不给路径行号** —— 无法验证（见 TODO 补行号）。
- ⚠️ **照抄笔记** —— 本仓库不同模块不要重复。
- ⚠️ **忽略状态写入位置** —— 那是可靠性的关键。

## 5. 面试问答

**Q：主流开源 Harness 有哪些？各有什么设计取舍？（快手 / 蔚来）**

**A**：三套典型的：DeepSeek-Harness（内核化 + 插件，强扩展）、opencode（引擎 + 多前端，多端共享）、Pi（`pi-agent-core` 运行时 + 单进程 TUI）。主循环骨架都一样：读状态 → 组上下文 → 调模型 → 解析动作 → 执行工具 → 写状态 → 终止判定；差异在状态怎么存（事件溯源 vs 会话）、中断怎么处理、扩展怎么做。

> **追问**：为什么要对比三套？
> **答**：看差异才知道设计取舍 —— 同一问题不同解法，背后的约束不同。比如 dsh 选内核化是为了插件生态，opencode 选引擎化是为了多前端。

## 6. 关联卡片

- [[01-Harness是什么-与框架运行时的区别]]
- [[03-工具系统与策略管道]]
- [[11-三大Harness对比矩阵]]
- 深潜层：[[D2-Harness工程]]（主循环的深水区）
- 本地资产：`../learning-docs/deepseek-harness/06-Agent主循环源码精读.md`、`../learning-docs/opencode/04-Agent主循环源码精读.md`、`../learning-docs/pi/04-pi-agent-core运行时.md`

## 待补 TODO

- [ ] 补三套主循环的源码路径与行号（需读源码确认）
- [ ] 补同一张图上的三方控制流对比图
- [ ] 补各自「终止判定」的差异
