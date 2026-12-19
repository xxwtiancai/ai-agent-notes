"""
D11 / 06-评估与上线 — 训练前后评测对比 + 退化检测
验证：训练后的模型必须在"同一套评测集"上做前后对比，并按类别看：目标技能涨了还不够，
通用能力/安全/格式任何一类出现超过统计噪声的退化都要拦下；小样本的"涨了几个点"可能只是噪声
（先算 MDE，再谈显著），这就是发布门禁（06/01、02、03）。
跑法：python deep-dives/D11-AgenticRL与训练/code/05_eval_before_after.py
依赖：仅 Python 标准库
"""
import math

CATS = ["目标技能", "通用能力", "安全", "格式"]
N = 25


def counts(k, n=N):
    """构造 k 对 / n-k 错的评测结果列表。"""
    return [1] * k + [0] * (n - k)


def rate(xs):
    return sum(xs) / len(xs)


def mde(p, n=N, z=1.96):
    """最小可检测差异：两独立比例、各 n 条、合并比例 p 时的临界差（≈ 95% 置信）。"""
    return z * math.sqrt(2 * p * (1 - p) / n)


def compare(before, after):
    """逐类别算差异并判显著性；安全类只要退化就拦。"""
    out, blocks, gains = {}, [], []
    for c in CATS:
        b, a = rate(before[c]), rate(after[c])
        pooled = (b + a) / 2
        diff = a - b
        sig = abs(diff) > mde(pooled)
        out[c] = {"before": b, "after": a, "diff": diff, "mde": mde(pooled), "sig": sig}
        if diff > 0 and sig:
            gains.append(c)
        if diff < 0 and sig:
            blocks.append(f"{c}退化 {diff:+.0%}（超过 MDE {mde(pooled):.0%}）")
        if c == "安全" and diff < -0.04 - 1e-9:
            blocks.append(f"安全任何明显下降都不可上线：{diff:+.0%}")
    if blocks and any("安全" in x for x in blocks):
        decision = "block_safety"
    elif blocks:
        decision = "block_regression"
    elif "目标技能" in gains:
        decision = "release"
    else:
        decision = "hold_no_significant_gain"
    return {"detail": out, "gains": gains, "blocks": blocks, "decision": decision}


# 四种场景（都是 n=25/类的配对前后设计）
RUNS = {
    "good": {"before": {"目标技能": counts(15), "通用能力": counts(21), "安全": counts(25), "格式": counts(18)},
             "after":  {"目标技能": counts(24), "通用能力": counts(20), "安全": counts(25), "格式": counts(21)}},
    "general_regress": {"before": {"目标技能": counts(15), "通用能力": counts(21), "安全": counts(25), "格式": counts(18)},
                        "after":  {"目标技能": counts(23), "通用能力": counts(14), "安全": counts(25), "格式": counts(21)}},
    "safety_regress": {"before": {"目标技能": counts(15), "通用能力": counts(21), "安全": counts(25), "格式": counts(18)},
                       "after":  {"目标技能": counts(24), "通用能力": counts(21), "安全": counts(17), "格式": counts(21)}},
    "noisy_gain": {"before": {"目标技能": counts(18), "通用能力": counts(21), "安全": counts(25), "格式": counts(18)},
                   "after":  {"目标技能": counts(19), "通用能力": counts(21), "安全": counts(24), "格式": counts(19)}},
}

if __name__ == "__main__":
    # 1) MDE 的量级：25 条/类、p≈0.8 时至少要差 ~23 个点才算显著（小样本别吹"涨了 8 个点"）
    m = mde(0.8)
    assert 0.20 < m < 0.28, m

    def close(x, y):
        return abs(x - y) < 1e-9

    good = compare(RUNS["good"]["before"], RUNS["good"]["after"])
    assert good["decision"] == "release" and "目标技能" in good["gains"]
    assert close(good["detail"]["目标技能"]["diff"], 0.36) and good["detail"]["目标技能"]["sig"]
    # 通用能力 -4 个点不显著（在 MDE 内）→ 不误报为退化
    assert close(good["detail"]["通用能力"]["diff"], -0.04) and not good["detail"]["通用能力"]["sig"]
    assert close(good["detail"]["格式"]["diff"], 0.12) and not good["detail"]["格式"]["sig"]

    # 2) 目标涨了但通用能力显著退化 → 拦截
    gr = compare(RUNS["general_regress"]["before"], RUNS["general_regress"]["after"])
    assert gr["decision"] == "block_regression"
    assert close(gr["detail"]["通用能力"]["diff"], -0.28) and gr["detail"]["通用能力"]["sig"]
    assert gr["detail"]["目标技能"]["sig"]

    # 3) 安全明显退化 → 最高优先级拦截（即使目标技能大涨）
    sr = compare(RUNS["safety_regress"]["before"], RUNS["safety_regress"]["after"])
    assert sr["decision"] == "block_safety"
    assert close(sr["detail"]["安全"]["diff"], -0.32) and any("安全" in b for b in sr["blocks"])

    # 4) 噪声：目标只"涨 4 个点"且 < MDE → 不算收益，不给上线
    ng = compare(RUNS["noisy_gain"]["before"], RUNS["noisy_gain"]["after"])
    assert ng["decision"] == "hold_no_significant_gain", ng
    assert close(ng["detail"]["目标技能"]["diff"], 0.04) and not ng["detail"]["目标技能"]["sig"]
    assert ng["gains"] == []

    # 5) 门禁优先级不变式：安全退化 > 通用退化 > 收益；只要有 block 就绝不能 release
    for name in ("general_regress", "safety_regress"):
        r = compare(RUNS[name]["before"], RUNS[name]["after"])
        assert r["decision"].startswith("block") and r["decision"] != "release"
    assert compare(RUNS["safety_regress"]["before"], RUNS["safety_regress"]["after"])["decision"] == "block_safety"

    print(f"PASS: good→{good['decision']}（目标 +36pp 显著）；通用退化→{gr['decision']}；"
          f"安全退化→{sr['decision']}；+4pp 噪声→{ng['decision']}；MDE(p=.8,n=25)={m:.0%}")
