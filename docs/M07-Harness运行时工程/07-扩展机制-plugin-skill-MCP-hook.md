# 扩展机制：plugin、skill、MCP、hook

> **一句话结论**：Harness 的扩展机制决定「能力从哪来」—— **plugin** 加能力、**hook** 挂时机、**skill** 加说明、**MCP** 接外部工具；四者的共同问题是**权限边界**与**失败隔离**。

- **深度**：★★
- **所属**：[[M07-Harness运行时工程]]
- **依赖**：[[06-权限与安全模型-最小权限沙箱审计]]
- **后续**：[[08-模型接入抽象层-统一LLM-API]]

---

## 0. 这个问题在问什么

面试官问「扩展机制怎么设计」（字节）。
核心：**扩展 = 把第三方能力装进某个时机点** —— 要回答「装在哪、能拿到什么、失败怎么办」。

## 1. 核心框架

```
四种扩展点

  ① plugin   → 加能力（新工具/新命令）
  ② hook     → 挂时机（在「工具调用前 / 后」「会话开始 / 结束」插逻辑）
  ③ skill    → 加说明（按需加载的能力说明书，见 M03）
  ④ MCP      → 接外部工具（标准化协议，见 M03）

共同的三个问题：
  权限：扩展能拿到什么？（上下文？工具？文件？）
  隔离：扩展崩了会不会拖垮主循环？
  生效：热加载还是重启生效？
```

**要点**：

1. **hook 是「时机」不是「能力」** —— 在生命周期节点插逻辑（如调用前做校验/审计）。
2. **扩展要有权限边界** —— 扩展能读什么、能调什么，必须受限（最小权限）。
3. **扩展要失败隔离** —— 一个插件挂了不该拖垮主循环（try/catch + 超时）。
4. **skill 与 MCP 的细节归 M03** —— 这里只讲「在 Harness 里怎么挂」。

## 2. 最小模板

```python
# 扩展的三种挂载点最小实现
class Hooks:
    def __init__(self): self.before_tool, self.after_tool = [], []
    def on(self, where):
        def deco(fn):
            (self.before_tool if where == "before_tool" else self.after_tool).append(fn)
            return fn
        return deco

h = Hooks()

@h.on("before_tool")
def audit_hook(tool, args):
    print(f"[audit] before {tool}")

@h.on("after_tool")
def trim_hook(tool, result):
    return result[:100]                 # 裁剪

def call_tool(tool, args, fn):
    for f in h.before_tool: f(tool, args)       # 失败要隔离
    out = fn(tool, args)
    for f in h.after_tool: out = f(tool, out)
    return out

print(call_tool("search", {"q": "x"}, lambda t, a: "结果" * 50)[:20])
assert isinstance(call_tool("search", {}, lambda t, a: "结果" * 50), str)
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| plugin | 加工具/命令 | 要版本兼容 | 核心逻辑 |
| hook | 埋审核/审计/裁剪 | 会影响性能 | 不需要时机 |
| skill | 加说明 | 按需加载 | 工具少 |
| MCP | 接外部工具 | 协议开销 | 内部少量工具 |

**选择判据**：**加能力用 plugin/MCP；加时机用 hook；加说明用 skill；都要设权限与失败隔离。**

## 4. 坑与边界

- ⚠️ **扩展无权限边界** —— 扩展能拿到全部上下文与工具。
- ⚠️ **扩展挂了拖垮主循环** —— 没有 try/catch 与超时。
- ⚠️ **hook 改坏了状态** —— hook 要可回退。
- ⚠️ **热加载与状态不一致** —— 要想清楚生效时机。

## 5. 面试问答

**Q：Harness 的扩展机制怎么设计？**

**A**：四种扩展点：plugin 加能力、hook 挂时机（调用前/后、会话开始/结束）、skill 加说明（按需加载）、MCP 接外部工具。设计时要回答三个问题：权限（扩展能拿到什么）、隔离（崩了会不会拖垮主循环）、生效（热加载还是重启）。原则是最小权限 + 失败隔离 + 可回退。

> **追问**：hook 和 plugin 区别？
> **答**：plugin 加能力（新工具/命令）；hook 挂时机（在已有流程的节点插入逻辑）。前者是「多一个功能」，后者是「在某个点做点事」。

## 6. 关联卡片

- [[03-工具系统与策略管道]]
- [[06-权限与安全模型-最小权限沙箱审计]]
- [[08-FC-MCP-Skill-Subagent四者边界]]
- 深潜层：[[D2-Harness工程]]（扩展机制）
- 本地资产：`../learning-docs/deepseek-harness/11-扩展生态与模型接入.md`

## 待补 TODO

- [ ] 补三套扩展机制对照
- [ ] 补 hook 的生命周期节点清单
- [ ] 补扩展失败隔离的实现
