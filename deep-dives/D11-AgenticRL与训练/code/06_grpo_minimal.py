"""
D11 / 04-训练方法 — GRPO 最小实现（纯标准库数值演示）
验证：GRPO 用"同一 prompt 采一组 G 个回答，优势 = (奖励 − 组均值) / 组标准差"来替代 critic；
三个关键性质：组内优势均值为 0、组内奖励全相同时零更新、奖励整体平移不改变优势；
再加 KL 惩罚能限制策略漂移（04/02；05/03）。数值演示不是 GPU 训练（本实验未用真实模型实测）。
跑法：python deep-dives/D11-AgenticRL与训练/code/06_grpo_minimal.py
依赖：仅 Python 标准库
"""
import math
import random


def softmax(logits):
    m = max(logits)
    ex = [math.exp(z - m) for z in logits]
    s = sum(ex)
    return [e / s for e in ex]


class SoftmaxPolicy:
    def __init__(self, n_actions):
        self.logits = [0.0] * n_actions

    def probs(self):
        return softmax(self.logits)


def group_advantages(rewards):
    """GRPO 的核心公式：组内标准化。全部相等时 std=0 → 优势全 0（没有梯度信号）。"""
    g = len(rewards)
    mean = sum(rewards) / g
    var = sum((r - mean) ** 2 for r in rewards) / g
    std = math.sqrt(var)
    if std < 1e-12:
        return [0.0] * g
    return [(r - mean) / std for r in rewards]


def grpo_update(policy, actions, rewards, lr=0.6, kl_beta=0.0, ref_probs=None):
    """单步策略梯度：∇logπ(a) = onehot(a) − π；带可选 KL(π‖π_ref) 的线性惩罚项。"""
    adv = group_advantages(rewards)
    probs = policy.probs()
    grad = [0.0] * len(probs)
    for a, A in zip(actions, adv):
        for j in range(len(probs)):
            grad[j] += A * ((1.0 if j == a else 0.0) - probs[j])
    g = len(actions)
    for j in range(len(probs)):
        grad[j] /= g
        if kl_beta and ref_probs is not None:            # 近似 KL 梯度：(π − π_ref)
            grad[j] -= kl_beta * (probs[j] - ref_probs[j])
        policy.logits[j] += lr * grad[j]
    return adv


if __name__ == "__main__":
    # 1) 公式性质：均值 0；尺度/平移不变；全等 → 全 0
    a = group_advantages([0.2, 1.0, 0.4, 0.8])
    assert abs(sum(a)) < 1e-12
    a_shift = group_advantages([100.2, 101.0, 100.4, 100.8])
    assert all(abs(x - y) < 1e-9 for x, y in zip(a, a_shift))     # 平移不变性
    assert group_advantages([0.7, 0.7, 0.7, 0.7]) == [0.0, 0.0, 0.0, 0.0]
    assert a[1] > 0 and a[0] < 0                                   # 高于组均值得正优势

    # 2) 全等奖励 → 策略参数一步都不动（GRPO 不带 critic，就没有"绝对奖励偏高"的偏置）
    p0 = SoftmaxPolicy(3)
    before = list(p0.logits)
    acts = [0, 1, 2, 1]
    grpo_update(p0, acts, [0.5] * 4)
    assert p0.logits == before

    # 3) 训练：动作 1 的真实奖励最高（带采样噪声），40 步后其概率显著上升
    rng = random.Random(7)
    true_r = [0.2, 1.0, 0.3]
    policy = SoftmaxPolicy(3)
    p_init = policy.probs()[1]
    assert abs(p_init - 1 / 3) < 1e-12
    for _ in range(40):
        acts = rng.choices(range(3), weights=policy.probs(), k=8)     # 每组 G=8 条轨迹
        rewards = [max(0.0, true_r[a] + rng.gauss(0, 0.15)) for a in acts]
        grpo_update(policy, acts, rewards, lr=1.0)
    p_final = policy.probs()
    assert p_final[1] > 0.75 and p_final[1] > p_init + 0.4, p_final
    assert p_final[1] > p_final[0] and p_final[1] > p_final[2]

    # 4) 组大小影响：G=1 时组内只有一条轨迹 → 优势恒为 0 → 完全学不到东西（说明为什么必须成组采样）
    one = SoftmaxPolicy(3)
    b4 = list(one.logits)
    grpo_update(one, [1], [0.9])
    assert one.logits == b4

    # 5) KL 惩罚限制漂移：同一批采样与奖励，带 KL 的最终概率更靠近均匀参考策略
    strict = SoftmaxPolicy(3)
    ref = [1 / 3, 1 / 3, 1 / 3]
    rng2 = random.Random(7)
    for _ in range(40):
        acts = rng2.choices(range(3), weights=strict.probs(), k=8)
        rewards = [max(0.0, true_r[a] + rng2.gauss(0, 0.15)) for a in acts]
        grpo_update(strict, acts, rewards, lr=1.0, kl_beta=0.8, ref_probs=ref)
    drift_with = max(strict.probs()) - 1 / 3
    drift_free = max(p_final) - 1 / 3
    assert drift_with < drift_free, (drift_with, drift_free)
    assert strict.probs()[1] > 0.45          # 仍学到了信号，只是被 KL 拉住了

    print(f"PASS: 优势性质(均0/平移不变/全等不更新)通过；40 步后 p(action=1) "
          f"{p_init:.2f}→{p_final[1]:.2f}；G=1 不更新；KL 把最大漂移 {drift_free:.2f} 压到 {drift_with:.2f}")
