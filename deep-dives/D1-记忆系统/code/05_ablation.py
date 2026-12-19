"""
D1 / 05-评测与消融 — 消融实验：关掉长期记忆，对比任务成功率
验证：记忆的价值要用"成对消融"证明：同一批任务、同一随机数，只切掉长期记忆这一个因素，
看成功率差多少——差值应集中在"需要记忆"的任务上，不需要记忆的任务应该完全不变；
同时要看注入成本与样本量（效应小、样本少时差得不显著）（05/02、03、04）。
跑法：python deep-dives/D1-记忆系统/code/05_ablation.py
依赖：仅 Python 标准库
"""
import math
import random

P_NEED_MEM = 0.60        # 需要记住用户偏好的任务占比
P_BASE = 0.55            # 需要记忆的任务：无记忆时靠猜的成功率
P_MEM_UNNEEDED = 0.90    # 不需要记忆的任务：两种模式相同
RECALL_HIT = 0.85        # 有长期记忆时，正确召回偏好的概率
GAIN = 0.35              # 召回成功后成功率提升
TOK_BASE, TOK_INJECT = 1000, 150


def simulate(n, seed=11, recall_hit=None):
    hit_p = RECALL_HIT if recall_hit is None else recall_hit
    rng = random.Random(seed)
    rows = []
    for _ in range(n):
        need = rng.random() < P_NEED_MEM
        u = rng.random()                       # 共用同一个随机数 → 成对比较
        recall = rng.random() < hit_p          # 记忆是否命中（仅在有记忆时使用）
        if not need:
            ok_no, ok_mem = u < P_MEM_UNNEEDED, u < P_MEM_UNNEEDED
        else:
            ok_no = u < P_BASE
            ok_mem = u < (min(0.95, P_BASE + GAIN) if recall else P_BASE)
        rows.append({"need": need, "no": ok_no, "mem": ok_mem,
                     "tok_mem": TOK_BASE + (TOK_INJECT if (need and recall) else 0)})
    return rows


def summarize(rows):
    n = len(rows)
    s_no = sum(r["no"] for r in rows) / n
    s_mem = sum(r["mem"] for r in rows) / n
    need = [r for r in rows if r["need"]]
    un = [r for r in rows if not r["need"]]
    return {"n": n, "no": s_no, "mem": s_mem, "delta": s_mem - s_no,
            "need_delta": sum(r["mem"] for r in need) / len(need) - sum(r["no"] for r in need) / len(need),
            "unneeded_delta": (sum(r["mem"] for r in un) - sum(r["no"] for r in un)) / max(1, len(un)),
            "tok_no": TOK_BASE, "tok_mem": sum(r["tok_mem"] for r in rows) / n}


def z_score(p1, p2, n):
    p = (p1 + p2) / 2
    return (p1 - p2) / math.sqrt(2 * p * (1 - p) / n)


if __name__ == "__main__":
    rows = simulate(300)
    s = summarize(rows)

    # 1) 总体：开长期记忆后成功率显著提升（+15 个点以上）
    assert s["mem"] > s["no"] + 0.12, s
    assert z_score(s["mem"], s["no"], s["n"]) > 2.5

    # 2) 消融归因：提升只发生在"需要记忆"的任务上；不需要记忆的任务成对完全不变
    assert s["need_delta"] > 0.20, s
    assert abs(s["unneeded_delta"]) < 1e-12, s

    # 3) 反向消融：把"需要记忆"的任务单独拿出来关掉记忆 → 掉点就是记忆的净贡献
    need_rows = [r for r in rows if r["need"]]
    s_need = summarize(need_rows)
    assert abs(s_need["delta"] - s["need_delta"]) < 1e-12
    assert s_need["delta"] > 0.20 and s_need["no"] < s_need["mem"]

    # 4) 成本：记忆注入只增加 ~7% token，但每成功任务成本反而下降
    overhead = s["tok_mem"] / s["tok_no"] - 1
    assert 0.05 < overhead < 0.12, overhead
    cps_no = s["tok_no"] / s["no"]
    cps_mem = s["tok_mem"] / s["mem"]
    assert cps_mem < cps_no, (cps_mem, cps_no)

    # 5) 样本量陷阱：同样的效应（+18 个点）在 n=12 时 z<1.96 不显著 → 小样本消融别下结论
    z_small = z_score(s["mem"], s["no"], 12)
    z_large = z_score(s["mem"], s["no"], 300)
    assert z_small < 1.96 < z_large

    # 6) 效应量与召回率挂钩：召回率降到 0.3 时收益大幅缩水（记忆没被召回=没有记忆）
    low = summarize(simulate(300, seed=11, recall_hit=0.30))
    assert low["delta"] < s["delta"] * 0.55

    print(f"PASS: n=300 无记忆 {s['no']:.1%} → 有记忆 {s['mem']:.1%}（+{s['delta']:.1%}，z={z_score(s['mem'], s['no'], 300):.1f}）；"
          f"需记忆任务 +{s['need_delta']:.1%}、无需记忆任务 {s['unneeded_delta']:+.0%}；"
          f"token 开销 +{overhead:.1%}，每成功成本 {cps_no:.0f}→{cps_mem:.0f}；n=12 时 z={z_small:.2f} 不显著")
