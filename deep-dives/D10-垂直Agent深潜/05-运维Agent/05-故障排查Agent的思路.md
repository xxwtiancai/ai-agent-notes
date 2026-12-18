# 故障排查Agent的思路

> **一句话结论**：排查不是「猜」，是**假设 → 验证 → 排除**的闭环：**先取证据（日志 / 指标 / 变更记录）→ 列假设（按可能性排序）→ 逐个验证 → 更新假设**；**不确定时要说「证据不足」**而不是硬给结论；与 D3 的轨迹评测接口。

- **深度**：★★
- **所属**：[[D10-垂直Agent深潜]] / 05-运维Agent
- **依赖**：[[04-只读操作与写操作的分离]]
- **后续**：[[06-为什么运维Agent风险最高]]

---

## 0. 这个问题在问什么

「线上挂了，Agent 怎么查？」—— 施工图要求：**流程 + 证据收集 + 不确定性处理**。

## 1. 核心框架

```
排查闭环

  ① 取证据    timeline（什么时候开始）× 变更记录 × 指标异常 × 错误日志
  ② 列假设    按可能性排序（最近的变更 > 容量 > 依赖 > 代码）
  ③ 逐个验证  用只读工具查 → 证实 / 排除 → 更新假设
  ④ 结论      最可能根因 + 证据链 + 不确定度
  ⑤ 建议      修复方案（L2）→ 执行需审批（L3/L4）

  不确定性处理：证据不足 → 说「证据不足 + 下一步该查什么」，不要硬下结论
```

**排查步骤表**

| 步 | 动作 | 工具 | 输出 |
|---|---|---|---|
| 1 | 定时间线 | 日志 / 指标 | 开始时间、范围 |
| 2 | 看变更 | 变更记录 | 最近有无发布 / 配置改 |
| 3 | 提假设 | — | 排序的假设列表 |
| 4 | 验证 | 只读查询 | 证实 / 排除 |
| 5 | 下结论 | — | 根因 + 证据 + 置信 |

## 2. 最小模板

```python
def rank_hypotheses(evidence: dict) -> list[str]:
    h = []
    if evidence.get("recent_deploy"):
        h.append("最近变更导致")
    if evidence.get("resource_saturation"):
        h.append("容量 / 资源瓶颈")
    if evidence.get("dependency_error"):
        h.append("依赖故障")
    h.append("代码缺陷")
    return h

def investigate(hypotheses: list[str], check: dict) -> dict:
    confirmed, ruled_out = [], []
    for h in hypotheses:
        r = check.get(h)
        if r == "yes": confirmed.append(h)
        elif r == "no": ruled_out.append(h)
    if confirmed:
        return {"root_cause": confirmed[0], "confidence": "high", "ruled_out": ruled_out}
    if ruled_out:
        return {"root_cause": None, "confidence": "low",
                "next": "证据不足，建议继续采集：..."}
    return {"root_cause": None, "confidence": "unknown"}

hs = rank_hypotheses({"recent_deploy": True, "resource_saturation": False})
assert hs[0] == "最近变更导致"
r = investigate(hs, {"最近变更导致": "yes"})
assert r["root_cause"] == "最近变更导致" and r["confidence"] == "high"
r2 = investigate(["容量 / 资源瓶颈"], {"容量 / 资源瓶颈": "no"})
assert r2["root_cause"] is None and r2["confidence"] == "low"
print(hs)
```

## 3. 变体与权衡

| 策略 | 定位速度 | 准确 | 何时用 |
|---|---|---|---|
| 猜一个原因 | 快 | 低 | 不推荐 |
| 假设-验证闭环 | 中 | 高 | 推荐 |
| 全量指标巡检 | 慢 | 中 | 无明确症状 |
| 只给证据不下结论 | 慢 | 高 | 不确定时 |

**选择判据**：**「有证据支持这个根因吗？」** —— 没有就说「不确定 + 下一步」，别把猜测当结论。

## 4. 坑与边界

- ⚠️ **只讲流程不讲不确定性** —— 施工图常见错误；要「证据不足」的处理。
- ⚠️ **跳过变更记录** —— 大多数故障和最近变更有关。
- ⚠️ **把相关性当因果** —— 指标变了不等于原因。
- ⚠️ **排查阶段就执行写操作** —— 排查只用只读（见 04 卡）。
- **边界**：轨迹 / 评测归 D3；本卡讲**排查思路**。

## 5. 面试问答

**Q：运维故障排查 Agent 的思路是什么？**

**A**：假设-验证闭环：先取证据（时间线、变更记录、指标异常、错误日志），列假设并按可能性排序（最近的变更 > 容量 > 依赖 > 代码），用只读工具逐个验证，证实或排除，最后给出根因 + 证据链 + 置信度。关键是不确定性要诚实说：证据不足时给「还需查什么」而不是硬下结论；排查阶段只用只读工具，执行修复才走审批。

> **追问**：为什么把「最近的变更」排第一？
> **A**：因为大多数线上故障与最近的发布/配置变更相关 —— 这是经验上最高先验的假设，验证也便宜（查变更记录）。

## 6. 关联卡片

- [[04-只读操作与写操作的分离]]
- [[03-变更的影响面评估]]
- [[06-为什么运维Agent风险最高]]

## 待补 TODO

- [ ] 补「证据清单」的字段（时间线 / 变更 / 指标）
- [ ] 补「置信度」的表述规则
