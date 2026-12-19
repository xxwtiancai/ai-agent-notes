# 项目 A：手写 mini-agent 框架

> **一句话结论**：不依赖任何 agent 框架，从零实现一个能跑的 mini-agent —— **Loop + 工具 + 死循环防护 + 上下文压缩 + 事件日志 + 评测**；目的是证明「能造轮子」，不只是「会调库」。

- **深度**：★★★
- **所属**：[[M10-交付项目系统设计与求职]]
- **依赖**：[[01-简历项目设计-三个项目的STAR-D]]
- **后续**：[[03-项目B-MCP工具中台与知识Agent]]

---

## 0. 这个问题在问什么

面试官问「你手写过 Agent 吗」—— 如果你只写过框架调用，这题答不深。
项目 A 就是回答这题的素材。

## 1. 核心框架

```
项目 A 的必备能力（6 项）

  □ ① Agent Loop（observe → think → act → observe）
  □ ② 工具注册与 schema 生成（从函数签名自动生成 JSON Schema）
  □ ③ 死循环三层防护（轮次上限 / 重复检测 / 预算）
  □ ④ 上下文压缩（带不可压缩清单）
  □ ⑤ 事件日志与回放
  □ ⑥ 5 个示例 + 20 条评测脚本
```

**验收标准**：
- 代码 ≤ 1000 行（手写可控）
- 能跑通 5 个示例（天气 / 文件 / 代码执行 / 检索 / 多工具）
- 评测脚本 20 条，成功率有数字

## 2. 最小模板

```python
# 项目 A 的最小骨架（单文件可跑）
class MiniAgent:
    def __init__(self, llm, tools):
        self.llm, self.tools, self.events = llm, tools, []

    def run(self, goal, max_steps=8):
        for _ in range(max_steps):
            out = self.llm(goal, self.events, list(self.tools))
            if out["type"] == "final":
                return out["text"]
            if out["tool"] not in self.tools:            # 工具名校验
                obs = f"未知工具 {out['tool']}"
            else:
                obs = self.tools[out["tool"]](**out["args"])
            self.events.append({"tool": out["tool"], "obs": str(obs)[:100]})
        return "达到最大步数"

print("项目 A 的意义：每一层都自己写过 —— 面试问「框架替你做了什么」时能答")

# 自测：工具调用→回灌→终止；未知工具名返回可读错误而不是崩溃
class _L:
    def __init__(self, outs): self.outs = outs
    def __call__(self, goal, events, tools): return self.outs.pop(0)
a = MiniAgent(_L([{"type": "tool", "tool": "搜", "args": {"q": 1}}, {"type": "final", "text": "完成"}]),
              {"搜": lambda q: f"结果{q}"})
assert a.run("查一下") == "完成" and a.events[0]["obs"] == "结果1"
a2 = MiniAgent(_L([{"type": "tool", "tool": "不存在", "args": {}}, {"type": "final", "text": "ok"}]), {})
assert a2.run("x") == "ok" and a2.events[0]["obs"].startswith("未知工具")
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 单文件最小版 | 学习 | 功能少 | — |
| 模块化（Loop/工具/上下文/日志分开） | 完整 | 更多代码 | 极简 |
| 加 pip 打包 | 可展示 | 额外工作 | — |

**选择判据**：**先单文件跑通，再模块化；能 pip 安装更好。**

## 4. 坑与边界

- ⚠️ **import 了框架** —— 失去意义。
- ⚠️ **没有评测** —— 只有 demo。
- ⚠️ **没有事件日志** —— 无法回放、无法复盘。
- ⚠️ **没有失败分析** —— 面试会问「失败在哪」。

## 5. 面试问答

**Q：介绍一下你的 mini-agent 项目。**

**A**：从零手写了一个 mini-agent 框架（不依赖 LangChain/LangGraph）：包含 Loop、工具注册与 schema 生成、死循环三层防护、带不可压缩清单的上下文压缩、事件日志与回放；配 5 个示例和 20 条评测脚本，成功率 X%。为什么不用现成框架：一是学习要看清每一层；二是可控 —— 出了问题知道改哪。

> **追问**：框架替你做了什么？
> **答**：状态持久化、并行、恢复、可观测这些「生产化」的事 —— 所以手写过之后看框架的节点/边/checkpoint，就能一眼明白它在封装什么。

## 6. 关联卡片

- [[01-简历项目设计-三个项目的STAR-D]]
- [[03-项目B-MCP工具中台与知识Agent]]
- 深潜层：[[D2-Harness工程]]（真 Harness 的复杂度）

## 待补 TODO

- [ ] 补一个完整的项目 A 代码目录
- [ ] 补 20 条评测脚本
- [ ] 补 README 模板与数字
