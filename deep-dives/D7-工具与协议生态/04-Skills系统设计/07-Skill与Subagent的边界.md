# Skill与Subagent的边界

> **一句话结论**：**Skill 是「知识 / 步骤」，Subagent 是「隔离的执行者」** —— Skill 解决「怎么做」（按需加载的方法），Subagent 解决「在哪做」（独立上下文避免污染）；典型组合是 **Skill 指导流程、Subagent 执行重活**。

- **深度**：★★
- **所属**：[[D7-工具与协议生态]] / 04-Skills系统设计
- **依赖**：[[06-模型如何被引导调用一个Skill]]
- **后续**：[[08-设计一套Skill系统-完整方案]]、[[09-Skill的权限与安全]]

---

## 0. 这个问题在问什么

「Skill 和 Subagent 是不是一回事？」—— 边界要清：一个是方法包，一个是执行隔离。

## 1. 核心框架

```
边界对照（一句话版）

  Skill    = 按需加载的「怎么做」          共享主上下文
  Subagent = 独立上下文的「谁去做」        隔离脏活，只回结果

  组合：Skill 告诉主 Agent「流程分三步」，
        第三步要读 20 篇长文档 → 派生 Subagent 去做 → 只回摘要
```

**边界对照表**

| 维度 | Skill | Subagent |
|---|---|---|
| 本质 | 知识 / 步骤（方法） | 执行单元（隔离上下文） |
| 上下文 | 加载进当前上下文 | 自己的上下文，主侧只留结果 |
| 加载方式 | 描述命中后读正文 | 任务分派 |
| 成本 | 正文 token（一次性） | 独立会话成本（可能更大） |
| 权限 | 声明 allowed-tools | 独立授权、可更小（见 D6 · 04） |
| 适用 | 复杂流程 / 规范 / 模板 | 重上下文 / 隔离不确定性 / 可并行 |

**何时用哪个**

| 场景 | 用 Skill | 用 Subagent | 为什么 |
|---|---|---|---|
| 退款有 10 步审核规范 | ✅ | | 方法要复用 |
| 读 30 篇文档给出摘要 | | ✅ | 上下文重、不想污染主侧 |
| 探索型任务、试错多 | | ✅ | 脏上下文隔离 |
| 写格式化回复 | ✅ | | 轻量方法 |
| 需要独立权限执行 | | ✅ | 权限可更小、可审计 |

## 2. 最小模板

```python
def choose_mechanism(task: dict) -> str:
    if task.get("heavy_context") or task.get("exploratory") or task.get("parallel"):
        return "subagent"
    if task.get("reusable_procedure") or task.get("needs_checklist"):
        return "skill"
    return "inline"

assert choose_mechanism({"heavy_context": True}) == "subagent"
assert choose_mechanism({"reusable_procedure": True}) == "skill"
assert choose_mechanism({"needs_checklist": True, "heavy_context": False}) == "skill"
assert choose_mechanism({}) == "inline"
print(choose_mechanism({"parallel": True}))
```

## 3. 变体与权衡

| 做法 | 上下文成本 | 复杂度 | 何时不用 |
|---|---|---|---|
| 只用 Skill | 低 | 低 | 上下文会被脏活撑爆 |
| 只用 Subagent | 高（每个子会话） | 中 | 只是「步骤多」没有隔离需求 |
| **Skill 指导 + Subagent 执行** | 中 | 中高 | 推荐用于重任务 |
| Skill 里直接写脚本做 | 低 | 中 | 要跑代码 → 必须沙箱 |

**选择判据**：**「难在方法还是难在上下文？」** —— 难在方法 → Skill；难在上下文 → Subagent。

## 4. 坑与边界

- ⚠️ **混淆** —— 施工图常见错误；先讲「知识 vs 执行」一句，再给对照表。
- ⚠️ **用 Subagent 做「只是步骤多」的任务** —— 白白多一份上下文成本，且丢细节。
- ⚠️ **Skill 里塞死步骤让 Subagent 照搬** —— 子 Agent 看不到主上下文细节，要给足输入。
- **边界**：Subagent 的上下文隔离归 D5 · 06；子 Agent 的权限衰减见 D6 · 04（04 卡）；协作模式归 D8。

## 5. 面试问答

**Q：Skill 和 Subagent 有什么区别？什么时候用哪个？**

**A**：Skill 是知识/步骤包，按需加载进当前上下文，解决「怎么做」；Subagent 是独立上下文的执行者，解决「在哪做」—— 隔离重上下文和不确定性，主侧只留结果。判据是难在方法还是难在上下文：流程规范用 Skill，读几十篇文档、探索试错、并行任务用 Subagent。组合用法是 Skill 描述流程，其中重的一步派生 Subagent。成本上 Subagent 不便宜（独立会话），不要用它做「只是步骤多」的事。

> **追问**：Subagent 的权限要不要比主 Agent 小？
> **A**：默认要 —— 按 D6 的委托衰减原则，子 Agent 的权限是父级的子集，且带有效期；临时任务只给完成它所需的工具。

## 6. 关联卡片

- [[01-Skill是什么-与MCP与Rule的边界]]
- [[06-模型如何被引导调用一个Skill]]
- [[08-设计一套Skill系统-完整方案]]

## 待补 TODO

- [ ] 补「Skill 指导 Subagent」的最小示例（任务分派 + 回传）
- [ ] 补子 Agent 权限衰减的接口要求（与 D6 · 04 对齐）
