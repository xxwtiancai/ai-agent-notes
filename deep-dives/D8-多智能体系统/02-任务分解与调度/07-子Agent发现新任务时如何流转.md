# 子Agent发现新任务时如何流转

> **一句话结论**：子 Agent 发现「还需要做 X」不能直接自己干 —— 要**上报（提案）→ 主 Agent 校验（是否重复 / 是否在原计划内 / 预算够不够）→ 批准或拒绝 → 入队**；高危或超预算要**走审批（D6）**；核心风险是**任务膨胀**（每个新任务又生出新任务）→ 要**数量上限 + 去重 + 预算**。

- **深度**：★★
- **所属**：[[D8-多智能体系统]] / 02-任务分解与调度
- **依赖**：[[06-子任务失败可回退与进度可观测]]
- **后续**：[[08-任务拆分阶段的错误传播]]

---

## 0. 这个问题在问什么

「子 Agent 干着干着发现还得做别的，怎么处理？」—— 面经 7.13；核心是**流转机制 + 防膨胀**。

## 1. 核心框架

```
新任务流转四步

  ① 提案   子 Agent 发「new_task_request」（目标 / 为什么需要 / 预算）
  ② 校验   主 Agent：重复吗？在原计划内吗？会改变目标吗？预算够吗？
  ③ 决策   自动入队（低危、预算内） / 审批（高危、超预算） / 拒绝并说明原因
  ④ 入队   新任务带 parent_task_id 与来源，纳入进度与预算

  防任务膨胀三招：
    数量上限   每任务最多新增 N 个（如 3）
    去重       语义重复的提案合并
    预算      新任务计入总预算，超了直接拒绝
```

**流转决策表**

| 情况 | 处理 | 谁决定 |
|---|---|---|
| 低危、预算内、原计划内 | 自动入队 | 主 Agent |
| 需要新工具 / 新权限 | 审批（D6） | 人 / 授权审批 |
| 与已有任务重复 | 合并 | 主 Agent |
| 改变目标 / 范围扩大 | 上报用户确认 | 用户 |
| 超预算 / 超数量上限 | 拒绝并说明 | 主 Agent |

## 2. 最小模板

```python
class TaskBoard:
    def __init__(self, max_new: int = 3, budget: int = 10):
        self.items: list[dict] = []
        self.max_new = max_new
        self.budget = budget

    def _dup(self, goal: str) -> bool:
        return any(goal == t["goal"] for t in self.items)

    def propose(self, goal: str, cost: int, high_risk: bool = False) -> str:
        if self._dup(goal):
            return "merge_duplicate"
        if len(self.items) >= self.max_new:
            return "reject_limit"                 # 防膨胀：数量上限
        if cost > self.budget:
            return "reject_budget"
        if high_risk:
            return "need_approval"                # 高危走审批
        self.items.append({"goal": goal, "cost": cost})
        self.budget -= cost
        return "accepted"

b = TaskBoard(max_new=2, budget=5)
assert b.propose("补查物流", 2) == "accepted"
assert b.propose("补查物流", 2) == "merge_duplicate"
assert b.propose("重发邮件", 3, high_risk=True) == "need_approval"
assert b.propose("再查一次", 2) == "accepted"
assert b.propose("再来", 1) == "reject_limit"    # 超数量上限
print(b.items, b.budget)
```

## 3. 变体与权衡

| 机制 | 灵活性 | 失控风险 | 何时用 |
|---|---|---|---|
| 子 Agent 自主加任务 | 最高 | 高（膨胀） | 沙箱 / 研究型 |
| 提案 + 主校验（本卡） | 中高 | 中低 | 推荐 |
| 一律审批 | 低 | 最低 | 高危 / 强合规 |
| 不允许新任务 | 最低 | 无 | 固定流程 |

**选择判据**：**「这个新任务会不会改变目标或花钱？」** —— 会就走审批；只是补齐细节可自动入队但计预算。

## 4. 坑与边界

- ⚠️ **无防膨胀机制** —— 施工图常见错误；数量上限 + 去重 + 预算。
- ⚠️ **子 Agent 自己就干了** —— 绕过计划与预算，重复劳动、越权。
- ⚠️ **新任务不带 parent** —— 事后无法回答「为什么做了这个」。
- ⚠️ **审批流被无限触发** —— 低危自动入队，别把审批当默认（审批疲劳，D6 · 03）。
- **边界**：审批与权限归 D6 · 03；预算护栏归 D2 · 01；新任务对原计划的影响由主 Agent 重规划（见 08 卡）。

## 5. 面试问答

**Q：子 Agent 执行中发现还需要做别的事，怎么处理？**

**A**：不让它直接干 —— 走提案 → 校验 → 决策 → 入队：子 Agent 发提案（目标、为什么、预算），主 Agent 校验是否重复、是否在原计划内、是否改变目标、预算是否够；低危且预算内自动入队，需要新权限或高危走审批（D6），重复的合并，改目标的上报用户。最关键的是防任务膨胀：每个任务最多新增 N 个任务、去重、新任务计入总预算。新任务要带 parent_task_id 才可追溯。

> **追问**：为什么不放开让子 Agent 自己加任务？
> **A**：因为会膨胀 —— 每个任务又生新任务，预算和范围失控，事后也没法回答「为什么做了这个」；提案机制在灵活性和可控之间折中，低危自动入队避免审批疲劳。

## 6. 关联卡片

- [[06-子任务失败可回退与进度可观测]]
- [[08-任务拆分阶段的错误传播]]
- 协作：D6 · 03 权限与审批

## 待补 TODO

- [ ] 补新任务 proposal 的字段（目标 / 理由 / 预算 / parent）
- [ ] 补面经 7.13 的原始问法（标来源与日期）
