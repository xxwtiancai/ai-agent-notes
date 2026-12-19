# plugin 与 hook 机制

> **一句话结论**：**plugin 是「加能力」**（新工具/命令），**hook 是「挂时机」**（在调用前/后、会话开始/结束插逻辑）；两者都要有**生命周期、失败隔离、权限边界**；hook 改状态要可回退。

- **深度**：★★
- **所属**：[[D2-Harness工程]] / 06-扩展机制
- **依赖**：[[05-沙箱逃逸的工程防线]]
- **后续**：[[02-skill的加载与披露]]

---

## 0. 这个问题在问什么

「扩展机制怎么设计」—— 插件生态是 Harness 竞争力的关键（见 D2 08 的源码对照）。

## 1. 核心框架

```
plugin vs hook

  plugin  注册新能力（工具/命令/子 Agent）    生命周期：加载 → 注册 → 调用 → 卸载
  hook    挂到已有流程的时机点               时机：before_tool / after_tool / session_start / session_end

设计要点：
  生命周期   加载/初始化/销毁 明确
  失败隔离   一个扩展挂了不拖垮主循环
  权限边界   扩展能拿到什么（上下文/工具/文件）
  可回退     hook 改了状态要能还原
```

## 2. 最小模板

```python
class Hooks:
    def __init__(self): self.before = []; self.after = []
    def add(self, where, fn):
        (self.before if where == "before_tool" else self.after).append(fn)

h = Hooks()
h.add("before_tool", lambda tool, args: print(f"[audit] {tool}"))
h.add("after_tool", lambda tool, out: out[:50])       # 裁剪

def call(tool, args, fn):
    for f in h.before: f(tool, args)
    out = fn(tool, args)
    for f in h.after: out = f(tool, out)
    return out

out = call("search", {"q": "x"}, lambda t, a: "结果" * 40)
print(out)
assert len(out) == 50                       # after 钩子把输出裁到 50 字符
assert len(h.before) == 1 and len(h.after) == 1
```

## 3. 变体与权衡

| 做法 | 适用 | 代价 | 何时不用 |
|---|---|---|---|
| plugin | 加工具/命令 | 要版本兼容 | 核心逻辑 |
| hook | 审计/裁剪/前置校验 | 影响性能 | 不需要时机 |
| 失败隔离 | 任何扩展 | 错误处理 | — |

**选择判据**：**加能力用 plugin，加时机用 hook；都要权限边界 + 失败隔离。**

## 4. 坑与边界

- ⚠️ **扩展无权限边界** —— 能拿到全部上下文。
- ⚠️ **扩展挂了拖垮主循环** —— 没 try/catch + 超时。
- ⚠️ **hook 改坏状态** —— 不可回退。

## 5. 面试问答

**Q：plugin 和 hook 有什么区别？**

**A**：plugin 加能力（新工具/命令），hook 挂时机（调用前/后、会话开始/结束）。两者都要生命周期明确、失败隔离、权限边界；hook 改状态要可回退。

> **追问**：扩展崩了怎么办？
> **答**：失败隔离 —— try/catch + 超时；崩了就跳过该扩展，不拖垮主循环。

## 6. 关联卡片

- [[02-skill的加载与披露]]
- [[04-扩展的权限边界]]
- 入门版：[[07-扩展机制-plugin-skill-MCP-hook]]
- 本地资产：`../learning-docs/deepseek-harness/11-扩展生态与模型接入.md`

## 待补 TODO

- [ ] 补三套扩展机制对照
- [ ] 补 hook 的完整时机点表
