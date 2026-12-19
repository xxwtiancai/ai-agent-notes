"""
M09 / 02 — LLM-as-judge 的校准：与人工一致率 + 位置偏好检测
验证：judge 必须与人工标注对齐；成对比较换顺序后结论应稳定
跑法：python code/M09/llm_judge.py
依赖：标准库（用确定性 MockJudge 演示，换掉 judge() 即可接真实 API）
"""


def agreement(human: list[int], pred: list[int]) -> float:
    """一致率：judge 与人工在同一批样本上判断一致的占比。"""
    assert len(human) == len(pred) and human
    return sum(h == p for h, p in zip(human, pred)) / len(human)


def cohen_kappa(human: list[int], pred: list[int]) -> float:
    """扣除随机一致后的 kappa（二分类）：>0.6 可接受，>0.8 好。"""
    n = len(human)
    po = agreement(human, pred)
    h1, p1 = sum(human) / n, sum(pred) / n
    pe = h1 * p1 + (1 - h1) * (1 - p1)
    return 1.0 if pe == 1 else round((po - pe) / (1 - pe), 3)


def position_consistency(judge_pair, pairs: list[tuple[str, str]]) -> float:
    """成对比较：A/B 正反各测一次，判断不变的比例。"""
    stable = 0
    for a, b in pairs:
        ab = judge_pair(a, b)                        # 返回 "A" 或 "B"
        ba = judge_pair(b, a)                        # 交换顺序
        flipped = {"A": "B", "B": "A"}[ba]           # 换回同一参照
        stable += (ab == flipped)
    return round(stable / len(pairs), 3)


class MockJudge:
    """确定性 mock：长度偏好（good 偏向长答案）+ 位置偏好（pair 永远选 A）。"""
    def good(self, answer: str) -> int:
        return int(len(answer) >= 12)

    def pair(self, a: str, b: str) -> str:
        return "A"                                   # 永远选先出现的 → 换序翻结论


class CalibratedJudge:
    def good(self, answer: str) -> int:
        return int("结论" in answer and "待核实" not in answer)

    def pair(self, a: str, b: str) -> str:
        score = lambda x: (("结论" in x and "待核实" not in x), len(x))
        if score(a) > score(b):
            return "A"
        if score(b) > score(a):
            return "B"
        return "A"


if __name__ == "__main__":
    answers = [
        "结论：答案是 42。", "不知道", "结论：需要看配置。", "随便写写",
        "结论：由三层组成。", "待核实", "结论：先评测再做。", "嗯嗯嗯",
    ]
    human = [1, 0, 1, 0, 1, 0, 1, 0]
    long_bias = [MockJudge().good(x) for x in answers]
    calibrated = [CalibratedJudge().good(x) for x in answers]

    a_bias, a_cal = agreement(human, long_bias), agreement(human, calibrated)
    k_bias, k_cal = cohen_kappa(human, long_bias), cohen_kappa(human, calibrated)
    assert a_bias < 0.8 and a_cal == 1.0
    assert k_cal == 1.0 and k_bias < 0.6
    assert k_bias < k_cal

    pairs = [("结论：先评测再上线。", "不知道"), ("结论：基于 pgvector 即可。", "不行")]
    p_bias = position_consistency(MockJudge().pair, pairs)
    p_cal = position_consistency(CalibratedJudge().pair, pairs)
    assert p_bias < 1.0 and p_cal == 1.0        # 位置偏好的 judge 换序会翻结论

    print(f"一致率: 长度偏好 {a_bias:.2f} vs 校准后 {a_cal:.2f}")
    print(f"kappa: {k_bias} vs {k_cal} | 位置一致: {p_bias} vs {p_cal}")
    print("结论：judge 上生产前，必须算与人工的一致率/kappa，并做 A/B 换序稳定性测试")
