# DPO与偏好数据的构建

> **一句话结论**：DPO（Direct Preference Optimization）**不用奖励模型、不用在线采样** —— 直接用**偏好对（chosen / rejected）**在离线数据上对齐；**偏好数据从哪来**：**成功 vs 失败轨迹**、**好答案 vs 差答案（人工）**、**模型自评排序**；**适用**是「有稳定偏好但没环境做 RL」；**局限**是依赖偏好质量、容易学表面特征；*（DPO: Rafailov et al. 2023, arXiv:2305.18290）*

- **深度**：★★
- **所属**：[[D11-AgenticRL与训练]] / 03-训练方法
- **依赖**：[[02-PPO与GRPO在AgentRL中的对比]]
- **后续**：[[04-LoRA与全量微调的取舍]]

---

## 0. 这个问题在问什么

「DPO 的偏好数据怎么构建、什么时候用 DPO？」—— 施工图提醒：**偏好数据来源单一** 是常见错误。

## 1. 核心框架

```
DPO 机制（一句话）

  直接在离线偏好对上优化：拉高 chosen 的相对概率、压低 rejected
  —— 不需要单独训练奖励模型，不需要在线采样

  偏好数据来源（避免单一）
    ① 成功 vs 失败轨迹（同任务配对）
    ② 人工标注（好 / 差答案，带理由）
    ③ 模型自评 / 排序（多候选排序，再人工校验）
    ④ 规则生成（如更长 / 更准 / 不越权）

  触发：只要有 pair 数据，就能用 DPO 替代 reward model
```

**偏好来源表**

| 来源 | 成本 | 质量 | 风险 | 何时用 |
|---|---|---|---|---|
| 成功 vs 失败配对 | 低 | 中 | 噪声（环境错） | 有轨迹 |
| 人工标注 | 高 | 高 | 规模小、偏差 | 质量优先 |
| 模型自评 | 低 | 中 | 偏见（长度 / 位置） | 辅助 |
| 规则生成 | 低 | 中 | 覆盖窄 | 明确规则（越权 / 格式） |

## 2. 最小模板

```python
def dpo_loss_margin(chosen_logp: float, rejected_logp: float,
                    beta: float = 0.1) -> float:
    """DPO 的隐含奖励差：r = beta * (logp_chosen - logp_rejected)"""
    return round(beta * (chosen_logp - rejected_logp), 4)

# 训练目标是让 chosen 相对 rejected 的 logp 差变大
before = dpo_loss_margin(-1.0, -1.5)
after = dpo_loss_margin(-0.8, -1.8)
assert after > before

def valid_pair(pair: dict) -> bool:
    return (pair.get("prompt") and pair.get("chosen") and
            pair.get("rejected") and pair["chosen"] != pair["rejected"])

pair = {"prompt": "退这笔单", "chosen": "调 refund(≤1000)", "rejected": "直接退 5000"}
assert valid_pair(pair) is True
assert valid_pair({"prompt": "x", "chosen": "a", "rejected": "a"}) is False
```

## 3. 变体与权衡

| 方法 | 需要环境 | 需要偏好 | 稳定性 | 何时用 |
|---|---|---|---|---|
| DPO | 否 | 是 | 中 | 无环境 |
| PPO | 是（采样） | 否（奖励） | 中高 | 有环境 |
| GRPO | 是（采样） | 否（组内） | 中 | 可成组 |
| SFT | 否 | 否（只需成功） | 高 | 基础 |

**选择判据**：**「有没有可交互环境 / 能不能拿到大量可采样的奖励？」** —— 没有就 DPO；有且奖励可靠才上 RL。

## 4. 坑与边界

- ⚠️ **偏好数据来源单一** —— 施工图常见错误；三类以上更好。
- ⚠️ **成功 vs 失败配对环境噪声** —— 环境失败当 rejected 会教错。
- ⚠️ **chosen / rejected 的 prompt 模板不一致** —— 等于噪声。
- ⚠️ **以表面特征当偏好**（长度 / 格式）—— 学到错误偏好。
- **边界**：奖励设计见 05 子域；失败轨迹取舍见 D11 · 02 · 02 卡。

## 5. 面试问答

**Q：DPO 是什么？偏好数据怎么构建？**

**A**：DPO 直接在离线偏好对上对齐，不训奖励模型也不在线采样 —— 拉高 chosen 相对概率、压低 rejected。偏好数据至少三类来源：同任务的成功 vs 失败轨迹配对；人工标注的好 / 差答案（带理由）；模型自评 / 排序 + 人工校验；也可以用规则生成（如越权 / 格式）。注意事项：不要把环境失败当模型失败；chosen 与 rejected 的 prompt 模板要一致；小心学到长度 / 位置的表面偏好。DPO 适合「没有环境做 RL 但能拿到偏好」的场景。

> **追问**：DPO 和 SFT 的关系？
> **A**：SFT 只学成功轨迹（模仿）；DPO 额外利用「失败 / 较差」作对比，把「什么是差」也利用上；通常先 SFT 再做 DPO。

## 6. 关联卡片

- [[02-PPO与GRPO在AgentRL中的对比]]
- [[02-成功轨迹与失败轨迹的取舍]]
- [[04-LoRA与全量微调的取舍]]

## 待补 TODO

- [ ] 补 DPO 在 Agent 场景的应用要点（标出处）
- [ ] 补偏好标注的规范（理由 must 写）
