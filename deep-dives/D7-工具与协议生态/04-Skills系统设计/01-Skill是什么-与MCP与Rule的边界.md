# Skill是什么-与MCP与Rule的边界

> **一句话结论**：**Skill 是按需加载的「操作手册 + 可选脚本」**，不是新协议 —— 它和 MCP、Rule、Subagent 分属四件事：**Rule 是常驻规则、MCP 是工具接入协议、Skill 是渐进披露的能力包、Subagent 是独立上下文的执行者**；四者正交、可组合。

- **深度**：★★★（7 家问过）
- **所属**：[[D7-工具与协议生态]] / 04-Skills系统设计
- **依赖**：[[08-FC-MCP-Skill-Subagent四者边界]]（入门版）
- **后续**：[[02-渐进式披露的原理与实现]]、[[07-Skill与Subagent的边界]]

---

## 0. 这个问题在问什么

「Skill 和 MCP、Rule、Subagent 有什么区别？」—— 概念边界题，7 家以上问过；答错一句就暴露没做过。

## 1. 核心框架

```
四层关系（不是谁取代谁，是各管一层）

  Rule        常驻系统提示 / 约定     → 永远在上下文里
  Skill       按需加载的能力包       → 名字+描述常驻，正文按需读
  MCP         工具的接入协议         → 工具怎么被发现和调用
  Subagent    独立上下文的执行者     → 脏活隔离、结果回传

  调用链示意：
  模型读到 Skill 名/描述 → 判断「这任务用得上」→ 加载 Skill 正文（可能含脚本）
       → 正文指引模型去用某些 MCP 工具 / 执行脚本 / 必要时起 Subagent
```

**边界对照表**

| 维度 | Rule | MCP | Skill | Subagent |
|---|---|---|---|---|
| 管什么 | 全局约定 | 工具接入 | 能力包（方法 + 脚本） | 独立上下文执行 |
| 何时加载 | 总是 | 连接时发现 | **按需渐进** | 按需派生 |
| 占上下文 | 永久 | 工具 schema 常驻 | 名字+描述常驻，正按需 | 主上下文只留结果 |
| 能否执行代码 | 否 | 提供工具 | 可携带脚本 | 是（独立跑） |
| 例子 | 「回复用中文」 | 订单查询工具 | 「如何做退款审核」 | 「批量分析 50 份文档」 |

**常见混淆澄清**

| 混淆 | 澄清 |
|---|---|
| Skill = MCP 的替代 | 不是：Skill 不负责工具接入，它指导**怎么用**工具 |
| Skill = 大 prompt | 不是：它有名字/描述/正文/附件的**分层加载**结构 |
| Skill = Rule | 不是：Rule 常驻，Skill 按需（否则就退回全量注入） |
| Skill = Subagent | 不是：Skill 是知识/步骤，Subagent 是执行隔离 |

## 2. 最小模板

```python
LAYERS = {
    "rule":     {"when_loaded": "always",      "owns": "全局约定",     "exec": False},
    "mcp":      {"when_loaded": "on_connect",  "owns": "工具接入",     "exec": True},
    "skill":    {"when_loaded": "on_demand",   "owns": "能力包/方法",  "exec": True},
    "subagent": {"when_loaded": "on_dispatch", "owns": "独立上下文执行", "exec": True},
}

def route(need: str) -> str:
    if need == "约定一直生效":
        return "rule"
    if need == "接外部工具":
        return "mcp"
    if need == "复杂步骤按需加载":
        return "skill"
    if need == "隔离脏上下文":
        return "subagent"
    return "unclear"

assert route("接外部工具") == "mcp"
assert route("复杂步骤按需加载") == "skill"
assert route("约定一直生效") == "rule"
assert route("隔离脏上下文") == "subagent"
print(route("混合任务"))
```

## 3. 变体与权衡

| 组合 | 说明 | 何时用 |
|---|---|---|
| Skill + MCP | Skill 教方法，MCP 给工具 | 最常见 |
| Skill + Subagent | Skill 指导流程，Subagent 执行隔离 | 重任务 |
| 只有 Rule | 简单行为约束 | 小助手 |
| 用 Skill 承载工具 | 把工具说明写进 Skill | 工具少且静态，可不接 MCP |

**选择判据**：**看「东西是常驻的还是按需的 / 是接入还是方法」** —— 常驻约定→Rule；接工具→MCP；按需方法→Skill；隔离执行→Subagent。

## 4. 坑与边界

- ⚠️ **四者混为一谈** —— 本子域核心禁止项；先画四层图再答。
- ⚠️ **说 Skill 取代 MCP** —— Skill 不提供工具接入协议。
- ⚠️ **说 Skill 就是大 prompt** —— 忽略了渐进披露的分层结构。
- **边界**：Skill 与 MCP 的协议层关系见 [[05-MCP与FC的正交关系]]；Skill 上下文侧实现归 D5 · 07。

## 5. 面试问答

**Q：Skill 和 MCP、Rule、Subagent 有什么区别？**

**A**：四层：Rule 是常驻约定，永远在上下文里；MCP 是工具的接入协议，解决工具怎么被发现和调用；Skill 是按需加载的能力包，名字和描述常驻、正文按需读，可以带脚本；Subagent 是独立上下文的执行者，用于隔离脏活。它们是正交的：Skill 的正文可以指引用哪些 MCP 工具、也可以提到需要起 Subagent。最容易被混的是「Skill 取代 MCP」—— 不是，Skill 不解决工具接入，只解决方法和步骤的按需加载。

> **追问**：为什么不把 Skill 直接写进系统提示？
> **A**：因为上下文有限 —— 全量常驻会占满窗口、稀释注意力；Skill 的价值正是**名字+描述常驻、正文按需**的分层加载（渐进披露），只有命中时才付全文的 token。

## 6. 关联卡片

- [[02-渐进式披露的原理与实现]]
- [[07-Skill与Subagent的边界]]
- [[05-MCP与FC的正交关系]]
- 入门版：[[08-FC-MCP-Skill-Subagent四者边界]]

## 待补 TODO

- [ ] 补「7 家问过」的出处（面经来源与日期）
- [ ] 补 Anthropic Skills 官方文档的定义要点（标 URL 与访问日期）
