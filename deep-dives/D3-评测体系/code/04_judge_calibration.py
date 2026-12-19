"""
D3 / 03-03-04-06 — LLM-judge 校准：人工 10 条 vs judge 的偏差量化与修正
验证：
  1) 原始 judge 存在「长答案给高分」的偏差：长答案段平均偏差明显高于短答案段
  2) 用分段偏差做修正（长答案 -1 分）后 MAE 明显下降
  3) 人机一致率 / 二分类 kappa 要一起报；不能只看平均分
跑法：python deep-dives/D3-评测体系/code/04_judge_calibration.py
依赖：标准库
"""

# 字段：id, 有事实(fact), 有引用(cite), 答案长度, 人工分(1-5)
ITEMS = [
    ("S1", True,  True,  40, 5),
    ("S2", True,  False, 45, 3),
    ("S3", False, True,  50, 2),
    ("S4", False, False, 30, 1),
    ("S5", False, False, 35, 1),
    ("L1", True,  True,  120, 4),
    ("L2", True,  False, 120, 3),
    ("L3", False, True,  110, 1),
    ("L4", False, False, 100, 1),
    ("L5", True,  True,  130, 4),
]
LONG = 80          # 长度阈值（字符）
BINARY = 4         # >=4 记为「可用」


def mock_judge(fact: bool, cite: bool, length: int) -> int:
    """确定性 mock：1 + 2*事实 + 1*引用 + 长答案 +1（clamp 到 1..5）。"""
    score = 1 + 2 * int(fact) + int(cite) + (1 if length > LONG else 0)
    return max(1, min(5, score))


def mae(human: list[int], pred: list[int]) -> float:
    return round(sum(abs(h - p) for h, p in zip(human, pred)) / len(human), 3)


def binary_agree(human: list[int], pred: list[int]) -> tuple[float, float]:
    hb = [int(x >= BINARY) for x in human]
    pb = [int(x >= BINARY) for x in pred]
    n = len(hb)
    po = sum(a == b for a, b in zip(hb, pb)) / n
    ph, pp = sum(hb) / n, sum(pb) / n
    pe = ph * pp + (1 - ph) * (1 - pp)
    kappa = 1.0 if pe == 1 else round((po - pe) / (1 - pe), 3)
    return round(po, 3), kappa


if __name__ == "__main__":
    human = [it[4] for it in ITEMS]
    lengths = [it[3] for it in ITEMS]
    raw = [mock_judge(it[1], it[2], it[3]) for it in ITEMS]

    # ① 原始偏差：长答案段比短答案段偏高
    short_idx = [i for i, L in enumerate(lengths) if L <= LONG]
    long_idx = [i for i, L in enumerate(lengths) if L > LONG]
    bias = [p - h for p, h in zip(raw, human)]
    short_bias = sum(bias[i] for i in short_idx) / len(short_idx)
    long_bias = sum(bias[i] for i in long_idx) / len(long_idx)
    assert round(short_bias, 3) == -0.2 and round(long_bias, 3) == 1.2, (short_bias, long_bias)
    assert long_bias - short_bias > 1.0

    # ② 修正：长答案统一 -1 分（用校准集学到的分段偏差）
    diff = round(long_bias - short_bias)                 # 1.4 → 1
    fixed = [max(1, min(5, p - (diff if L > LONG else 0))) for p, L in zip(raw, lengths)]
    mae_raw, mae_fixed = mae(human, raw), mae(human, fixed)
    assert mae_raw == 0.7 and mae_fixed == 0.2 and mae_fixed < mae_raw
    assert abs(sum(f - h for f, h in zip(fixed, human)) / len(human)) < 0.2

    # ③ 一致率与 kappa：修正前后都要报
    po_raw, k_raw = binary_agree(human, raw)
    po_fixed, k_fixed = binary_agree(human, fixed)
    assert po_raw == 0.9 and k_raw < 1.0
    assert po_fixed == 1.0 and k_fixed == 1.0

    print("item  len  human  raw  bias  fixed")
    for (iid, _, _, L, h), r, b, f in zip(ITEMS, raw, bias, fixed):
        print(f"{iid:<5} {L:<4} {h:<6} {r:<4} {b:+d}    {f}")
    print(f"分段偏差: short={short_bias:+.2f} long={long_bias:+.2f} → 修正规则: 长答案 -{diff}")
    print(f"MAE: {mae_raw} → {mae_fixed} | 一致率: {po_raw} → {po_fixed} | kappa: {k_raw} → {k_fixed}")
    print("结论：judge 上生产前必须做「分段偏差 + 人工一致性 + 修正后复测」三步校准")
