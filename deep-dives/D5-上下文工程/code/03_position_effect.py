"""
D5 / 02-注意力预算与context-rot — 把同一约束放头/中/尾，量化效果差异
验证：同一句约束放在不同位置，模型遵守率显著不同——头部与尾部高、中部低（lost in the middle）；
上下文越长整体越不稳；工程对策是把关键约束放头部 + 末尾复述（02/03、06）。
跑法：python deep-dives/D5-上下文工程/code/03_position_effect.py
依赖：仅 Python 标准库
"""
import random

TRIALS = 400


def follow_prob(pos, ctx_len):
    """U 形注意力曲线：越靠头/尾权重越高；上下文越长，基础权重越低（context rot）。"""
    primacy = 0.50 * pow(2.718281828, -pos * 4)
    recency = 0.40 * pos
    length_penalty = 0.06 * max(0, ctx_len - 2000) / 2000
    return max(0.0, 0.45 + primacy + recency - length_penalty)


def measure(pos, ctx_len, seed=0):
    """按跟随概率采样一块上下文，统计模型遵守率。概率按块抽样再判阈值，保留批次随机性。"""
    rng = random.Random(seed)
    ok = 0
    for _ in range(TRIALS):
        block = min(1.0, max(0.0, follow_prob(pos, ctx_len) + rng.gauss(0, 0.10)))
        if block >= 0.70:
            ok += 1
    return ok / TRIALS


if __name__ == "__main__":
    L = 4000
    head = measure(0.02, L, seed=1)      # 放最前面
    mid = measure(0.50, L, seed=2)       # 夹在长材料中间
    tail = measure(0.97, L, seed=3)      # 放最后
    # 1) 位置效应确实存在：中部遵守率远低于头尾
    assert head > mid + 0.20, (head, mid)
    assert tail > mid + 0.15, (tail, mid)
    assert head >= tail - 0.02

    # 2) 理论概率本身满足 U 形：w(0.5) 明显低于两端
    assert follow_prob(0.5, L) < follow_prob(0.02, L) - 0.15
    assert follow_prob(0.5, L) < follow_prob(0.97, L) - 0.08

    # 3) context rot：上下文变长，中部约束进一步失效
    mid_short = measure(0.5, 2000, seed=2)
    mid_long = measure(0.5, 8000, seed=2)
    assert mid_long < mid_short - 0.05, (mid_short, mid_long)
    assert follow_prob(0.5, 8000) < follow_prob(0.5, 2000)

    # 4) 对策：头部 + 末尾复述（两次独立机会）→ 遵守率高于只放头部
    def pass_rate(p):
        return p if p < 0.95 else 0.95
    def twice(a, b):
        pa, pb = pass_rate(a), pass_rate(b)
        return 1 - (1 - pa) * (1 - pb)
    both = twice(head, tail)
    assert both >= head and both > 0.95
    # 只放中部两次（其实是同一位置重复）没有用：两次位置权重相同
    mid_twice = twice(mid, mid)
    assert mid_twice < both - 0.15

    # 5) 摆放位置的量化收益：从"中部"改"头+尾"，遵守率提升
    gain = both - mid
    assert gain > 0.35

    print(f"PASS: 头 {head:.0%} / 中 {mid:.0%} / 尾 {tail:.0%}；头+尾 {both:.0%}；"
          f"长上下文(8k)中部 {mid_long:.0%} vs 短(2k) {mid_short:.0%}；中部改头+尾提升 {gain:.0%}")
