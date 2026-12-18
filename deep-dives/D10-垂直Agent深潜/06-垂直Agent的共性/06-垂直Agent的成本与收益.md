# 垂直Agent的成本与收益

> **一句话结论**：垂直 Agent 的 ROI = **业务收益（省人 / 提速 / 少错 / 增量收入） − 总成本（模型 / 工具 / 工程 / 运营 / 风险）**；**早期常是负的**（人工兜底 + 冷启动），要靠**任务量 × 成功率 × 单任务价值**翻正；**不要只讲收益** —— 要把**风险成本**（事故 / 合规 / 越权）算进去。

- **深度**：★★
- **所属**：[[D10-垂直Agent深潜]] / 06-垂直Agent的共性
- **依赖**：[[05-什么时候该用Workflow而不是Agent]]
- **后续**：本分支收尾 / 验收

---

## 0. 这个问题在问什么

「垂直 Agent 值不值得做？」—— 成本模型 + 收益模型 + ROI 判断；施工图提醒：**只讲收益**是常见错误。

## 1. 核心框架

```
ROI 模型

  收益 = 任务量 × 自动化率 × 单任务价值（省的人工 / 提速 / 少错 / 增量）
  成本 = 模型与工具（每任务） × 任务量
       + 工程（一次性） + 运营（人工兜底 / 标注 / 监控）
       + 风险成本（事故概率 × 单次损失）
  阶段性：冷启动期负 ROI（人工兜底高）→ 稳定期转正需要自动化率够高

  翻正条件：单任务价值 > 单任务成本 + 人工兜底分摊
```

**成本 / 收益表**

| 项 | 内容 | 特点 |
|---|---|---|
| 收益 | 省人力 · 提速 · 少错 · 增量 | 需业务口径 |
| 模型成本 | token · 工具 | 变动 |
| 工程成本 | 开发 · 评测 · 集成 | 一次性 / 折旧 |
| 运营成本 | 兜底人工 · 标注 · 监控 | 常被低估 |
| 风险成本 | 事故 × 损失 + 合规 | 常被忽略 |

## 2. 最小模板

```python
def roi(tasks: int, automation: float, value: float, cost_per_task: float,
        engineering: float, ops_month: float, risk_prob: float,
        risk_loss: float) -> dict:
    benefit = tasks * automation * value
    cost = tasks * cost_per_task + engineering + ops_month + tasks * risk_prob * risk_loss
    return {"benefit": round(benefit, 1), "cost": round(cost, 1),
            "roi": round((benefit - cost) / cost, 2) if cost else None,
            "positive": benefit > cost}

# 初期：任务少、自动化率低 → 负
early = roi(1000, 0.4, 2, 0.5, 50000, 20000, 0.01, 200)
assert early["positive"] is False
# 规模：任务多、自动化率高 → 正
scale = roi(100000, 0.8, 2, 0.3, 50000, 20000, 0.001, 200)
print(early, scale)
assert scale["positive"] is True

def break_even_tasks(value: float, automation: float, cost_per_task: float,
                     engineering: float, ops_month: float):
    fixed = engineering + ops_month
    unit = value * automation - cost_per_task
    return round(fixed / unit, 1) if unit > 0 else None

print("回本任务量:", break_even_tasks(2, 0.8, 0.3, 50000, 20000))
```

## 3. 变体与权衡

| 阶段 | 自动化率 | ROI | 策略 |
|---|---|---|---|
| 试点 | 低（人工兜底多） | 负 | 控投入，验证价值 |
| 扩量 | 中→高 | 转正 | 提自动化率、降兜底 |
| 稳定 | 高 | 正 | 优化成本与风险 |

**选择判据**：**「省下的人工成本 > 兜底人工 + 风险成本吗？」** —— 不是，就先别扩量。

## 4. 坑与边界

- ⚠️ **只讲收益** —— 施工图常见错误；成本与风险都要算。
- ⚠️ **忽略兜底人工** —— 自动化率 60% 意味着 40% 要人，成本比想象高。
- ⚠️ **不算风险成本** —— 越权事故一次就能吃掉全年收益。
- ⚠️ **一次性投入不折旧** —— 工程成本要摊。
- **边界**：成本口径与护栏归 D9；本卡讲**垂直场景 ROI 模型**。

## 5. 面试问答

**Q：垂直 Agent 的成本与收益怎么算？**

**A**：ROI：收益 = 任务量 × 自动化率 × 单任务价值（省人工/提速/少错/增量）；成本 = 每任务模型与工具成本 × 任务量 + 工程（一次性）+ 运营（人工兜底、标注、监控）+ 风险成本（事故概率 × 单次损失）。早期冷启动通常是负的（自动化率低、兜底人工多），要靠规模与自动化率转正；关键是「省下的人工 > 兜底人工 + 风险成本」。做规划时要算回本任务量，并且把风险成本算进去 —— 一次越权事故能吃掉全年收益。

> **追问**：为什么经常低估运营成本？
> **A**：因为自动化率不是 100% —— 剩下的要人兜底；还有标注、监控、规则维护。这些不是一次性的，是每月都有的固定开销。

## 6. 关联卡片

- [[04-垂直Agent该固化的部分]]
- [[05-什么时候该用Workflow而不是Agent]]
- [[01-怎么证明多Agent比单Agent好]]

## 待补 TODO

- [ ] 补某垂直场景的真实成本拆分（自研 / 标数据来源）
- [ ] 补「自动化率」与兜底人力关系的估算
