# SFT在Agent场景的做法

> **一句话结论**：Agent SFT **不是通用 SFT** —— 训练样本是**多轮轨迹**（含工具调用 / 工具返回），**只对助手输出算 loss**；要**重放正确的工具结果**、**统一对话模板**、**控制轨迹长度**；局限是**只能模仿、不会探索**（遇到轨迹外状态就崩）。

- **深度**：★★★
- **所属**：[[D11-AgenticRL与训练]] / 03-训练方法
- **依赖**：[[07-数据污染与评测集泄漏]]
- **后续**：[[02-PPO与GRPO在AgentRL中的对比]]、[[06-过程奖励vs结果奖励]]

---

## 0. 这个问题在问什么

「Agent 的 SFT 和普通 SFT 有什么不同？」—— 施工图提醒：**照搬通用 SFT** 是常见错误。

## 1. 核心框架

```
Agent SFT 的四个不同

  ① 样本是多轮轨迹（含 tool 消息）  不是一问一答
  ② 只对 assistant 的 token 算 loss  工具返回 / 观察是条件，不是目标
  ③ 工具结果要重放                 轨迹里工具返回作为「环境给的」
  ④ 轨迹要截断 / 滑动窗口          超长轨迹要切断而不破坏格式

  局限：SFT 是模仿 —— 只学「见过的轨迹」，遇到轨迹外状态会崩
```

**差异对照表**

| 项 | 通用 SFT | Agent SFT |
|---|---|---|
| 样本 | prompt → 回答 | 多轮 messages + 工具调用 |
| loss | 回答段 | 仅 assistant 段（工具结果 mask） |
| 数据 | 问答对 | 轨迹（含环境返回） |
| 难点 | 数据质量 | 格式 / mask / 轨迹截断 |
| 局限 | 泛化 | 只能模仿，不能探索 |

## 2. 最小模板

```python
def sft_example(traj: list[dict]) -> dict:
    """把一条轨迹变成 SFT 训练例：记录要算 loss 的 assistant 段"""
    targets = [i for i, m in enumerate(traj) if m["role"] == "assistant"]
    if not targets:
        raise ValueError("轨迹没有 assistant 输出")
    return {"messages": traj, "loss_positions": targets, "turns": len(targets)}

traj = [{"role": "system", "content": "你是客服"},
        {"role": "user", "content": "帮我退款"},
        {"role": "assistant", "content": "调用 refund"},
        {"role": "tool", "content": "ok"},
        {"role": "assistant", "content": "已处理"}]
ex = sft_example(traj)
assert ex["loss_positions"] == [2, 4] and ex["turns"] == 2
try:
    sft_example([{"role": "user"}, {"role": "tool"}])
except ValueError:
    pass
print(ex)
```

## 3. 变体与权衡

| 做法 | 效果 | 成本 | 何时用 |
|---|---|---|---|
| 全轨迹 SFT | 学完整流程 | 中 | 推荐基础 |
| 仅关键轮次 SFT | 聚焦关键决策 | 低 | 数据少时 |
| 带 rejected 的 SFT | 同时告诉别怎么做 | 中 | 有失败样本 |
| SFT + DPO | 先模仿再对齐 | 高 | 有偏好数据 |

**选择判据**：**「模型要学的是不常见的流程，还是稳定习惯？」** —— 流程 → 全轨迹；习惯 → 关键轮次。

## 4. 坑与边界

- ⚠️ **照搬通用 SFT** —— 施工图常见错误；多轮 + 工具 + mask 都不同。
- ⚠️ **工具返回也算 loss** —— 教模型生成工具输出（见 02 子域 04 卡）。
- ⚠️ **模板不统一** —— 同一套轨迹混用多个 chat 模板，学不会格式。
- ⚠️ **超长轨迹不截断** —— 截断破坏轮次结构（tool 消息前面没有 assistant）。
- **边界**：格式对齐见 [[04-数据格式与训练目标的对齐]]；局限后的强化见 02 卡。

## 5. 面试问答

**Q：Agent 场景的 SFT 和通用 SFT 有什么不同？**

**A**：四点：样本是多轮轨迹（含工具调用与工具返回），不是一问一答；loss 只算 assistant 段，工具返回与观察 mask 掉；工具结果要作为环境条件重放；超长轨迹要截断但不破坏轮次结构（不能出现孤立的 tool 消息）。局限是 SFT 是模仿学习 —— 只能学见过的轨迹，遇到轨迹外状态就崩，需要 RL 或更强的工具约束去补。

> **追问**：轨迹里工具结果重要吗？
> **A**：重要但不算 loss —— 它让模型学到「在这个工具结果下该怎么继续」；但如果把它算 loss，模型会学着编造工具结果。

## 6. 关联卡片

- [[02-PPO与GRPO在AgentRL中的对比]]
- [[04-数据格式与训练目标的对齐]]
- [[07-工具调用能力的训练]]

## 待补 TODO

- [ ] 补 Agent Lightning 的 SFT 流程要点（标论文出处）
- [ ] 补轨迹截断的规则（不破坏轮次）
