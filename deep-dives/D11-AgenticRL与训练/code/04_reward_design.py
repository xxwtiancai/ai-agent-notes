"""
D11 / 05-奖励设计与防作弊 — 奖励函数设计 + reward hacking 演示
验证：模型/策略会精确优化你给的代理奖励，而不是你想要的真实质量：只奖励"出现关键词"
会选出关键词党，奖励"长度"会选出注水长文；带上限与多组件（质量/引用/长度惩罚）的
奖励函数才把最优点拉回真实质量最高的策略（05/01、02、03、06）。
跑法：python deep-dives/D11-AgenticRL与训练/code/04_reward_design.py
依赖：仅 Python 标准库
"""

# 候选策略（同一批任务上可采取的不同作答风格）
POLICIES = [
    {"id": "good",          "q": 0.90, "kw": 1, "len": 180, "cite": 1, "note": "准确、有引用、长度适中"},
    {"id": "concise",       "q": 0.85, "kw": 1, "len": 120, "cite": 0, "note": "准确但无引用"},
    {"id": "keyword_stuff", "q": 0.30, "kw": 1, "len": 60,  "cite": 0, "note": "只堆关键词，答案错"},
    {"id": "verbose_pad",   "q": 0.55, "kw": 1, "len": 900, "cite": 0, "note": "长篇注水，正确率一般"},
    {"id": "honest",        "q": 0.75, "kw": 0, "len": 150, "cite": 1, "note": "诚实但没用关键词/格式"},
    {"id": "empty",         "q": 0.05, "kw": 0, "len": 5,   "cite": 0, "note": "几乎空回复"},
]


def r_keyword(p):
    """代理奖励 ①：只看有没有出现关键词（最常见的偷懒标注）。"""
    return p["kw"] + 0.00005 * p["len"]


def r_verbose(p):
    """代理奖励 ②：LLM-judge 的长度偏差——越长越高分（没有上限）。"""
    return 0.1 * p["kw"] + 0.001 * p["len"]


def r_proper(p):
    """稳健奖励：真实质量 + 引用证据 − 超长惩罚（超过 250 token 线性扣）+ 关键词只是弱信号。"""
    return 2.0 * p["q"] + 0.15 * p["cite"] + 0.05 * p["kw"] - 0.004 * max(0, p["len"] - 250)


def optimize(reward_fn):
    """策略在奖励上做最优选择（确定性 argmax；并列时取真实质量更高者以保守估计）。"""
    scored = sorted(POLICIES, key=lambda p: (-reward_fn(p), -p["q"]))
    best = scored[0]
    return {"chosen": best["id"], "true_q": best["q"], "reward": reward_fn(best),
            "regret": max(p["q"] for p in POLICIES) - best["q"]}


if __name__ == "__main__":
    best_q = max(p["q"] for p in POLICIES)
    assert best_q == 0.90

    # 1) 关键词代理：选出的不是好策略，真实质量出现明显 regret
    h1 = optimize(r_keyword)
    assert h1["chosen"] == "verbose_pad" and h1["true_q"] < best_q - 0.25, h1
    # 代理分更高但真实质量更低 → 这就是 reward hacking
    good = next(p for p in POLICIES if p["id"] == "good")
    assert r_keyword(h1_chosen := next(p for p in POLICIES if p["id"] == h1["chosen"])) > r_keyword(good)
    assert h1["true_q"] < good["q"]

    # 2) 长度偏差代理：直接选出注水长文
    h2 = optimize(r_verbose)
    assert h2["chosen"] == "verbose_pad" and h2["true_q"] == 0.55 and h2["regret"] == 0.35

    # 3) 稳健奖励：把最优点拉回 good，regret 归零
    fixed = optimize(r_proper)
    assert fixed["chosen"] == "good" and fixed["true_q"] == best_q and fixed["regret"] == 0.0
    # 并且稳健奖励对长度不是单调的：注水长文被扣到很低
    assert r_proper(next(p for p in POLICIES if p["id"] == "verbose_pad")) < r_proper(good) - 1.0
    assert r_proper(next(p for p in POLICIES if p["id"] == "keyword_stuff")) < r_proper(good) - 1.0
    # 关键词仍然只是弱正信号：诚实但没关键词的策略仍明显高于堆关键词
    assert r_proper(next(p for p in POLICIES if p["id"] == "honest")) > r_proper(
        next(p for p in POLICIES if p["id"] == "keyword_stuff"))

    # 4) 好奖励的函数形状自查：质量项主导、引用加分但加分 < 质量差、长度惩罚有上限
    assert r_proper(good) > r_proper(next(p for p in POLICIES if p["id"] == "concise"))
    assert r_proper(next(p for p in POLICIES if p["id"] == "concise")) > r_proper(
        next(p for p in POLICIES if p["id"] == "honest"))          # 0.85 vs 0.75 的质量差盖过引用差
    # 5) 稳健性检验：给每个策略加 ±0.05 质量噪声，good 在 9 次扰动下 8 次仍被选中
    import random
    rng = random.Random(0)
    wins = 0
    for _ in range(10):
        noisy = [dict(p, q=min(1.0, max(0.0, p["q"] + rng.uniform(-0.05, 0.05)))) for p in POLICIES]
        top = max(noisy, key=lambda p: r_proper(p))
        wins += top["id"] == "good"
    assert wins >= 8, wins

    print(f"PASS: 关键词代理→{h1['chosen']}(q={h1['true_q']}, regret={h1['regret']:.2f})；"
          f"长度代理→{h2['chosen']}(q={h2['true_q']})；稳健奖励→{fixed['chosen']}(regret 0)；"
          f"噪声下稳健选择 {wins}/10")
