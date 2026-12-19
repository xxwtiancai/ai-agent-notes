"""
D11 / 03-训练方法 — 最小 SFT 流程（轨迹 → 数据集 → 训练）
验证：SFT 的核心工程点是"只在 assistant 段算 loss"：把同一批轨迹跑成完整字符二元文法模型，
掩码训练（仅 assistant token）比不掩码训练在 assistant 段上 loss 更低、能原样复现回答，
而且改掉用户输入不会改变 assistant 段的训练对；这里用纯标准库做数值演示，不是 GPU 训练（03/01、05）。
跑法：python deep-dives/D11-AgenticRL与训练/code/03_sft_minimal.py
依赖：仅 Python 标准库（教学用最小数值实现；真实训练见卡片 04 的框架选型）
"""
import math

# 轨迹 → 训练样本：prompt(用户) → completion(助手)。三条轨迹共享同一种回答，便于验证生成
DATASET = [
    ("订单 A1001 退款 50 元，怎么处理？", "已处理，请查收。"),
    ("客户要退 30 元，订单 A1002，怎么处理？", "已处理，请查收。"),
    ("工单 T0003 申请退款 80 元，怎么处理？", "已处理，请查收。"),
]
ASSISTANT_PAIRS = None


def to_pairs(prompt, answer, mask=True):
    """返回 (prev_char, next_char) 对。mask=True 只保留 assistant 段（含边界那一个 token）。"""
    pairs = [(prompt[-1], answer[0])]                 # 第一个 assistant token 由 prompt 末尾条件生成
    if mask:
        pairs += [(answer[i], answer[i + 1]) for i in range(len(answer) - 1)]
    else:
        for txt in (prompt, answer):
            pairs += [(txt[i], txt[i + 1]) for i in range(len(txt) - 1)]
        pairs.append((prompt[-1], answer[0]))
    return pairs


class BigramLM:
    """加一平滑的字符二元模型：训练 = 数对，loss = 目标 token 的平均负对数似然。"""

    def __init__(self):
        self.counts, self.totals, self.vocab = {}, {}, set()

    def train(self, pairs):
        for a, b in pairs:
            self.counts.setdefault(a, {})
            self.counts[a][b] = self.counts[a].get(b, 0) + 1
            self.totals[a] = self.totals.get(a, 0) + 1
            self.vocab.add(a), self.vocab.add(b)
        return self

    def prob(self, a, b):
        v = len(self.vocab) + 1                         # 平滑：未见字符也留概率
        return (self.counts.get(a, {}).get(b, 0) + 1) / (self.totals.get(a, 0) + v)

    def loss(self, pairs):
        return sum(-math.log(self.prob(a, b)) for a, b in pairs) / len(pairs)

    def generate(self, prompt, max_chars=20):
        prev, out = prompt[-1], ""
        for _ in range(max_chars):
            cand = self.counts.get(prev, {})
            nxt = max(cand, key=lambda ch: (cand[ch], -ord(ch))) if cand else "。"
            out += nxt
            if nxt == "。":
                break
            prev = nxt
        return out


if __name__ == "__main__":
    masked_pairs = [p for pr, an in DATASET for p in to_pairs(pr, an, mask=True)]
    full_pairs = [p for pr, an in DATASET for p in to_pairs(pr, an, mask=False)]
    assert len(masked_pairs) == 3 * (1 + len(DATASET[0][1]) - 1)

    # 1) 掩码后的训练对不含用户段内部转移（用户文本里的字符转移不会进入梯度）
    user_chars = set("".join(pr for pr, _ in DATASET))
    ans_chars = set("".join(an for _, an in DATASET))
    masked_srcs = {a for a, _ in masked_pairs}
    assert masked_srcs <= ans_chars | {"？"}
    assert "退" not in masked_srcs and "款" not in masked_srcs      # 用户段的字不在训练对里
    assert len(full_pairs) > len(masked_pairs)

    # 2) 训练：掩码模型在 assistant 段上的 loss 低于不掩码模型（噪声 token 更少）
    m_mask = BigramLM().train(masked_pairs)
    m_full = BigramLM().train(full_pairs)
    eval_pairs = [p for pr, an in DATASET for p in to_pairs(pr, an, mask=True)]
    loss_mask, loss_full = m_mask.loss(eval_pairs), m_full.loss(eval_pairs)
    assert loss_mask < loss_full, (loss_mask, loss_full)
    # 也低于未训练的均匀分布基线 log(V)
    assert loss_mask < math.log(len(m_mask.vocab))

    # 3) 训练后能复现目标回答（贪心解码），这是"学到格式/话术"的最小证据
    gen = m_mask.generate("这个订单怎么处理？")
    assert gen == DATASET[0][1], gen

    # 4) 掩码的关键性质：更换用户输入内容（保留末尾问号）→ assistant 训练对集合完全不变
    new_prompt = "完全不同的用户输入 XYZ999，怎么处理？"
    a = set(to_pairs(DATASET[0][0], DATASET[0][1], mask=True))
    b = set(to_pairs(new_prompt, DATASET[0][1], mask=True))
    assert a == b
    a_full = set(to_pairs(DATASET[0][0], DATASET[0][1], mask=False))
    b_full = set(to_pairs(new_prompt, DATASET[0][1], mask=False))
    assert a_full != b_full                         # 不掩码时用户文本会改变训练对

    # 5) 数据量影响的边界：只用 1 条样本也能"背下"格式（贪心生成一致），但没有跨样本平滑，
    #    在整批评测对上 loss 更高；平滑保证未见字符仍有微弱概率而不是 0
    one = BigramLM().train(to_pairs(*DATASET[0], mask=True))
    assert one.generate("这个订单怎么处理？") == DATASET[0][1]
    assert one.loss(eval_pairs) > m_mask.loss(eval_pairs)
    unseen = "另一个任务，怎么处理？"
    assert 0 < one.prob(unseen[-1], "已") < 0.25

    print(f"PASS: assistant 段 loss 掩码 {loss_mask:.3f} < 不掩码 {loss_full:.3f}；"
          f"生成复现「{gen}」；换用户输入 assistant 训练对不变（{len(masked_pairs)} 对）")
