# 何时不该用多Agent-三条否定判据

> **一句话结论**：**多 Agent 不是默认选项** —— 三条否定判据：**任务无法真并行**、**需要共享大量上下文**、**复杂度会反噬（成本 / 调试 / 失败率放大）**；命中任一就**先用单 Agent + 好工具**（见 [[04-单Agent加好工具往往更好]]）。

- **深度**：★★★
- **所属**：[[D8-多智能体系统]] / 01-协作模式与选型
- **依赖**：[[01-五种模式-Supervisor-Hierarchical-Router-Debate-Pipeline]]
- **后续**：[[03-模式选型决策树]]、[[04-单Agent加好工具往往更好]]

---

## 0. 这个问题在问什么

「什么时候不该上多 Agent？」—— 面试高频质疑「多智能体是否真的能提升效率」；要先会**否定**再谈**肯定**。

## 1. 核心框架

```
三条否定判据（任一命中 → 别上多 Agent）

  ① 任务不可并行
       子步骤强依赖前一步的结果（线性对话 / 逐步推理）
       → 多 Agent 只是把串行切碎，增加通信成本

  ② 需要共享大量上下文
       每个子任务都要看同一份长文档 / 同一段对话历史
       → 复制上下文 = token 爆炸；不复制 = 各看一半做错

  ③ 复杂度反噬
       通信成本 + 调试难度 + 失败率放大 超过了收益
       → 单 Agent 加好工具就够

判断流程：
  能并行吗？──否──▶ 单 Agent
     │是
  能拆成独立上下文吗？──否──▶ 单 Agent（或用 D5 的上下文隔离但要算成本）
     │是
  收益（成功率 / 质量 / 延迟）> 成本（token / 调试 / 失败放大）吗？
     │否 ──▶ 单 Agent     │是 ──▶ 考虑多 Agent（见 03 决策树）
```

## 2. 最小模板

```python
def should_avoid_multiagent(parallelizable: bool, shared_context_tokens: int,
                            comm_overhead_ratio: float) -> dict:
    reasons = []
    if not parallelizable:
        reasons.append("任务不可并行")
    if shared_context_tokens > 4000:
        reasons.append("需要共享大量上下文")
    if comm_overhead_ratio > 0.3:
        reasons.append("通信成本/复杂度反噬")
    return {"avoid": bool(reasons), "reasons": reasons}

r1 = should_avoid_multiagent(False, 0, 0.0)
assert r1["avoid"] is True and "任务不可并行" in r1["reasons"]
r2 = should_avoid_multiagent(True, 8000, 0.1)
assert r2["avoid"] is True and "需要共享大量上下文" in r2["reasons"]
r3 = should_avoid_multiagent(True, 1000, 0.5)
assert r3["avoid"] is True and "通信成本/复杂度反噬" in r3["reasons"]
r4 = should_avoid_multiagent(True, 500, 0.1)
assert r4["avoid"] is False
print("negative criteria ok")
```

## 3. 变体与权衡

| 判定 | 替代方案 | 代价 | 何时仍要上多 Agent |
|---|---|---|---|
| 不可并行 | 单 Agent + 工具 | 无 | 串行但需多个独立视角（Debate） |
| 共享上下文大 | 单 Agent + 检索 | 摘要损失 | 上下文可拆成独立子集 |
| 复杂度反噬 | 简化流程 | 功能受限 | 收益可量化且显著 |
| 团队想「显得先进」 | —— | 全是坑 | **不要因此上** |

**选择判据**：**「拆开后各子 Agent 看到的东西够不够用 + 合起来是否真的更好」** —— 两个都要是肯定答案。

## 4. 坑与边界

- ⚠️ **只讲好处** —— 施工图常见错误；否定判据要≥3 条并给替代方案。
- ⚠️ **「多 Agent 看起来更先进」** —— 复杂度反噬是真实成本。
- ⚠️ **忽略上下文复制成本** —— 每个子 Agent 一份长上下文，token 成倍。
- ⚠️ **用多 Agent 掩盖单 Agent 工具设计差** —— 先修工具（D7 · 02 ACI）。
- **边界**：收益如何实测见 [[01-怎么证明多Agent比单Agent好]]；评分模型见 03 决策树。

## 5. 面试问答

**Q：什么时候不该用多 Agent？**

**A**：三条否定判据：一是任务不可真并行 —— 子步骤强依赖，切碎只是增加通信；二是需要共享大量上下文 —— 复制就 token 爆炸，不复制就各看一半做错；三是复杂度反噬 —— 通信成本、调试难度、失败率放大超过收益。命中任一就先单 Agent 加好工具；只有「可拆分、上下文可独立、收益可量化且显著」三个条件都满足，才考虑多 Agent。我还会先检查是不是单 Agent 的工具设计太差，被误诊成需要多 Agent。

> **追问**：有共享上下文但确实要并行怎么办？
> **A**：先看能不能把上下文拆成彼此独立的子集（比如按文档分段、按实体分片）；如果必须共享同一段，那并行的收益大打折扣 —— 不如单 Agent 顺序处理，减少复制成本。

## 6. 关联卡片

- [[01-五种模式-Supervisor-Hierarchical-Router-Debate-Pipeline]]
- [[04-单Agent加好工具往往更好]]
- [[01-怎么证明多Agent比单Agent好]]

## 待补 TODO

- [x] 口径：无公开阈值；按评测集实测「共享 vs 隔离」的质量/成本差决定（自研，可参照 `D5/code/05_subagent_isolation.py`）
- [ ] 补一个「被误诊为需要多 Agent」的真实案例形态
