# PPO与GRPO在AgentRL中的对比

> **一句话结论**：**PPO**（带价值网络的 actor-critic，裁剪重要性比）稳定但**显存与调参成本高**；**GRPO**（组内相对优势：同 prompt 采样多条、用组均值 / 标准差算优势，去掉价值网络）**省显存、锚定同题相对好坏**，但**依赖可采样的 rollout 与奖励**；**Agent 场景的差异**：多轮工具调用 → **长轨迹、稀疏奖励、环境交互成本** —— 两者都要解决**信用分配**与**环境重置**；*（PPO: Schulman et al. 2017, arXiv:1707.06347；GRPO: DeepSeekMath 2024, arXiv:2402.03300；DeepSeek-R1 2025, arXiv:2501.12948。具体细节以论文原文为准）*

- **深度**：★★★
- **所属**：[[D11-AgenticRL与训练]] / 03-训练方法
- **依赖**：[[01-SFT在Agent场景的做法]]
- **后续**：[[03-DPO与偏好数据的构建]]、[[05-多轮轨迹的信用分配]]

---

## 0. 这个问题在问什么

「PPO 和 GRPO 怎么选？Agent 场景有什么特殊？」—— 施工图要求：**对照表（机制 / 显存 / 稳定性 / 适用 / 何时不用）+ 论文出处 + Agent 特殊性**。

## 1. 核心框架

```
PPO（Proximal Policy Optimization）
  actor + critic（价值网络）· 用优势估计 · 裁剪重要性比限制步长
  优点：稳定成熟；缺点：要价值网络（显存 / 采样 / 调参）

GRPO（Group Relative Policy Optimization）
  同 prompt 采一组 rollout → 组内相对优势（去均值 / 除标准差）
  去掉价值网络 → 显存省；适合「同一题多条答案」
  前提：能采样多条 + 有可比奖励

Agent 场景特殊性
  · 奖励稀疏且延迟（任务成败在最后）
  · 轨迹长、环境交互贵（工具调用 / 浏览器）
  · 信用分配：哪一步做对了？
  · 环境要能重置 / 可复现
```

**对照表**

| 维度 | PPO | GRPO |
|---|---|---|
| 机制 | actor-critic + 优势 | 组内相对优势 |
| 价值网络 | 需要 | 不需要 |
| 显存 | 高 | 较低（省 critic） |
| 稳定性 | 成熟、稳健 | 依赖组内对比，奖励噪声敏感 |
| 适用 | 有可靠 value 训练 | 同题可多次采样、奖励可比 |
| 何时不用 | 显存紧 / rollout 便宜可成组 | 奖励噪声大、题目无法成组比较 |

## 2. 最小模板

```python
import math

def grpo_advantages(rewards: list[float]) -> list[float]:
    """组内相对优势：(r - mean) / std"""
    n = len(rewards)
    mean = sum(rewards) / n
    std = math.sqrt(sum((r - mean) ** 2 for r in rewards) / n) + 1e-8
    return [round((r - mean) / std, 3) for r in rewards]

# 同题 4 条轨迹：2 成功 2 失败 → 成功正优势、失败负优势
adv = grpo_advantages([1.0, 1.0, 0.0, 0.0])
assert adv[0] > 0 and adv[2] < 0
assert sum(adv) < 1e-6                        # 组内均值 ~0

def ppo_clip_ratio(ratio: float, adv: float, eps: float = 0.2) -> float:
    clipped = max(min(ratio, 1 + eps), 1 - eps)
    return round(min(ratio * adv, clipped * adv), 3)

assert ppo_clip_ratio(1.5, 1.0) == 1.2        # 超出 [0.8, 1.2] 被裁剪到 1.2
assert ppo_clip_ratio(0.5, 1.0) == 0.5        # 往下裁剪不生效（min 取 0.5）
print(adv)
```

## 3. 变体与权衡

| 方法 | 需要 | 显存 | 何时用 |
|---|---|---|---|
| PPO | critic + rollout | 高 | 有资源、要稳 |
| GRPO | 组内 rollout + 可比奖励 | 中 | 推荐（可成组时） |
| DPO | 离线偏好对 | 低 | 无环境 / 有偏好数据 |
| RLOO / 变体 | 组内基线 | 中 | 想省 critic 的变体 |

**选择判据**：**「能不能对同一题采多条并拿到可比奖励？」** —— 能 → GRPO；不能或奖励噪声大 → PPO / DPO。

## 4. 坑与边界

- ⚠️ **不讲 Agent 场景差异** —— 施工图常见错误；要讲长轨迹 / 稀疏奖励 / 信用分配 / 环境重置。
- ⚠️ **奖励噪声大的题硬做 GRPO** —— 组内对比被噪声主导。
- ⚠️ **不标论文出处** —— 必须标（arXiv 编号与年份）。
- ⚠️ **把 RL 当「自动提升」** —— 奖励设计错 → reward hacking（见 05 子域）。
- **边界**：信用分配见 [[05-多轮轨迹的信用分配]]；过程 / 结果奖励见 [[06-过程奖励vs结果奖励]]；奖励设计见 05 子域。

## 5. 面试问答

**Q：PPO 和 GRPO 有什么区别？在 Agent RL 里怎么选？**

**A**：PPO 是 actor-critic：价值网络估计优势 + 裁剪重要性比，成熟稳定但显存与调参成本高；GRPO 对同一 prompt 采一组轨迹，用组内相对优势（减均值除标准差），去掉价值网络，省显存但依赖能采样多条且奖励可比。Agent 场景的特殊性是：奖励稀疏且延迟（成败在最后）、轨迹长、环境交互贵、要环境重置 —— 两者都要先解决信用分配。选择：能同题多条采样且奖励可比 → GRPO；不能或奖励噪声大 → PPO 或 DPO。出处：PPO arXiv:1707.06347，GRPO 见 DeepSeekMath arXiv:2402.03300 / DeepSeek-R1 arXiv:2501.12948。

> **追问**：为什么 Agent 的奖励特别难设计？
> **A**：因为只有最后成败（稀疏）且延迟；中间步骤的好坏没有天然标签，于是要么做过程奖励（标注贵、易投机）要么做结果奖励（稀疏、信用分配难）。

## 6. 关联卡片

- [[01-SFT在Agent场景的做法]]
- [[05-多轮轨迹的信用分配]]
- [[06-过程奖励vs结果奖励]]

## 待补 TODO

- [ ] 补 GRPO 的细节（clip / KL 项）与论文公式出处
- [ ] 补 Agent RL 综述里 PPO/GRPO 应用统计（标出处）
