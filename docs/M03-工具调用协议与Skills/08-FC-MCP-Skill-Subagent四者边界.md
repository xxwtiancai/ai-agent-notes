# FC / MCP / Skill / Subagent 四者边界

> **一句话结论**：四者不在一个维度：**FC 是「怎么表达调工具」，MCP 是「怎么标准化接入工具」，Skill 是「怎么按需加载能力说明」，Subagent 是「怎么把子任务隔离出去」** —— 正交关系，不是替代链。

- **深度**：★★★
- **所属**：[[M03-工具调用协议与Skills]]
- **依赖**：[[01-Function-Calling原理-模型如何选工具]]、[[05-MCP原理-三种原语与传输]]
- **后续**：[[09-Skills与渐进式披露-为什么省token]]

---

## 0. 这个问题在问什么

「FC / MCP / Skill / Subagent 四者边界」被 7 家以上问过（字节 / 京东 / 美团 / 腾讯 / 阿里云 / 小红书 / B站）。
**只背定义一定答错**，因为出题人要看的是你能不能画出「它们各自管什么、在什么层面」。

## 1. 核心框架

```
四层关系（自下而上）

  ④ Subagent   「把子任务隔离出去做」—— 独立的上下文 + 独立的循环，只回收结论
  ────────────────────────────────────────────────────────
  ③ Skill      「按需加载能力说明」—— 名字+描述先露脸，用到才加载全文（省 token）
  ────────────────────────────────────────────────────────
  ② MCP        「标准化接入工具」—— client/server 协议，一次实现多处复用
  ────────────────────────────────────────────────────────
  ① FC         「表达调工具」—— 模型输出 {name, args}，你的代码执行
  ────────────────────────────────────────────────────────
     Tool 实现   真正干活的函数 / API / 沙箱
```

**边界对照表**：

| 维度 | FC | MCP | Skill | Subagent |
|---|---|---|---|---|
| 解决什么 | 模型怎么表达「要调工具」 | 工具怎么被标准化接入 | 能力说明怎么按需加载 | 子任务怎么隔离执行 |
| 控制方 | 模型 | 协议（client/server） | 模型（按描述决定是否加载） | 主 Agent（调度） |
| 是否占上下文 | 是（schema 进上下文） | 是（工具定义最终还要变 FC） | 否（常驻只有名字+描述） | 否（只回收结论） |
| 典型载体 | JSON `tool_call` | MCP Server | SKILL.md + 脚本 | 独立上下文 + 独立循环 |
| 关键词 | 意图 | 接入 | 披露 | 隔离 |

**推荐回答顺序**（面试时按这个讲）：先说「它们不在一个层面」，再自下而上逐层说一句，最后给正交性论证。

**正交性论证**：
- 你可以**不用 MCP** 直接用 FC（工具在本地定义）。
- 你也可以**有 MCP 但不用 Skill**。
- 有 Skill 不代表有 Subagent；Skill 是「说明书」，Subagent 是「另一个人」。
- 一个 MCP Server 可以既服务于主 Agent 又服务于 Subagent。

## 2. 最小模板

```python
# 把四者串起来跑一遍：看到它们的分工，而不是把它们当成替代关系
# ① FC：模型输出调用意图 → ② MCP：按协议路由到 server → ③ Skill：说明怎么用
# ④ Subagent：把任务隔离出去跑
def fc_call(model_out):                 # 模型给的 name/args
    return model_out["name"], model_out["arguments"]

def mcp_route(server, name, args):      # MCP：统一接入
    return server.call(name, args)

def skill_load(skills, name):           # Skill：按需加载说明
    return skills[name]["full_text"] if name in skills else None

def subagent_run(task, sub_loop):       # Subagent：隔离执行只回收结论
    return sub_loop(task)["conclusion"]      # 注意：只拿结论，不要过程

# 串一遍
mo = {"name": "export_report", "arguments": {"month": "2026-11"}}
name, args = fc_call(mo)
server = type("S", (), {"call": lambda self, n, a: f"{n} 导出完成"})()
print("① FC →", fc_call(mo))
print("② MCP →", mcp_route(server, name, args))
print("③ Skill →", skill_load({"export_report": {"full_text": "用法：export_report(month)"}}, "export_report"))
print("④ Subagent →", subagent_run("汇总本月数据", lambda t: {"conclusion": "已完成"}))
assert name == "export_report" and mcp_route(server, name, args) == "export_report 导出完成"
assert skill_load({"export_report": {"full_text": "用法"}}, "export_report") == "用法"
assert skill_load({}, "nope") is None
assert subagent_run("t", lambda t: {"conclusion": "ok"}) == "ok"   # 只回收结论
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 只用 FC（不用 MCP） | 单框架、少量工具 | 无法跨框架复用 | 要复用 / 跨系统 |
| FC + MCP | 跨框架接工具 | 多一跳协议 | 只有本地少量工具 |
| 加 Skill（渐进披露） | 工具/能力很多时 | 要维护 Skill 文档 | 工具少时没必要 |
| 加 Subagent | 子任务要隔离或并行 | 通信成本 + 复杂度 | 单 Agent 能做就别拆 |

**选择判据**：**工具怎么被调用靠 FC；要不要复用接入用 MCP；工具多到选不过来就上 Skill；子任务需要独立上下文才上 Subagent。** 逐层加，别一上来全上。

## 4. 坑与边界

- ⚠️ **说 MCP 取代 FC** —— 最典型的错误；两者正交。
- ⚠️ **把 Skill 当工具** —— Skill 是「用法说明 / 能力包」，不是可执行接口（可带脚本，但本质是文档）。
- ⚠️ **把 Subagent 当 Skill** —— Subagent 是「另一个执行单元」，Skill 是「说明书」。
- ⚠️ **以为 Skill 省 token 是因为「不加载工具」** —— 省是因为它**按需加载说明**（渐进式披露）。
- ⚠️ **四样全上但不治理** —— 越加越乱，选错工具概率上升。

## 5. 面试问答

**Q1：Prompt、MCP、Skills、Subagent 分别应该怎么理解？（字节）**

**A**：它们不在一个层面。Prompt 是「模型输入文本」；MCP 是「工具接入协议」；Skills 是「按需加载的能力说明」；Subagent 是「隔离出去的子任务执行单元」。自下而上：FC 表达「要调什么」→ MCP 管「工具怎么被接进来」→ Skill 管「能力说明怎么按需披露」→ Subagent 管「子任务怎么隔离」。四者是正交的，不是替代链。

> **追问 1**：FC、MCP、Skill 三者的边界在哪？（B站）
> **答**：FC 是「表达调工具」的机制；MCP 是「标准化接入」的协议；Skill 是「按需加载的能力说明」。可以只用 FC 不用 MCP；也可以有 Skill 不舍得用 MCP。
>
> **追问 2**：那 Skill 和 MCP 谁替代谁？
> **答**：不替代。MCP 解决「工具从哪来、怎么统一接」，Skill 解决「怎么用、什么时候用、附带什么脚本」。MCP 是「工具插座」，Skill 是「操作手册」。

**Q2：为什么要用 Skills 能减少 token 消耗？**

**A**：因为渐进式披露：常驻在上下文里的只有 Skill 的「名字 + 简短描述」，用到时才加载完整说明和附带文件。工具多的时候，全量注入所有说明会占掉大量上下文；按需加载能省下来。注意这是「说明」层面的省，不是工具定义本身。

> **追问**：那工具定义本身能省吗？
> **答**：也能 —— 用工具检索 / 分层 / 动态加载（见 10）。

**Q3：什么时候需要 Subagent？**

**A**：当子任务需要「独立上下文」或「并行」时。比如「在大量日志里找一个错误」—— 让子 Agent 去看，只把结论带回来，主上下文不被日志淹掉。缺点是通信成本、复杂度，以及子任务失败的回退设计。

## 6. 关联卡片

- [[01-Function-Calling原理-模型如何选工具]]
- [[05-MCP原理-三种原语与传输]]
- [[09-Skills与渐进式披露-为什么省token]]
- [[10-大规模工具集治理-检索分层权限]]
- 深潜层：[[D7-工具与协议生态]]（Skills 系统设计）
- 深潜层：[[D5-上下文工程]]（子 Agent 与上下文隔离）

## 待补 TODO

- [ ] 补一张「四者关系」的可视化 SVG
- [ ] 补「Skill 与 Rule、Subagent 的区别」对照（来自面经 7 家追问）
- [ ] 补 Skill 的字段设计示例
