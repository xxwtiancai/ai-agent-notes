"""
D8 / 06-收益评估 — 单 Agent vs 多 Agent 的对照实验（成本与成功率）
验证：多 Agent 不是免费的：按任务分层看收益，简单任务纯亏、复杂任务才可能赚；
是否划算取决于"复杂任务占比 p"与"失败代价"——忽略失败代价时的每成功成本会给出相反结论（06/01、02、04）。
跑法：python deep-dives/D8-多智能体系统/code/06_benefit_eval.py
依赖：仅 Python 标准库
"""
import random

# 成本单位 = 单 Agent 一次任务成本；失败代价以同一单位计
SINGLE = {"cost": 1.0, "ok_simple": 0.95, "ok_complex": 0.72}
MULTI = {"cost": 1.8, "ok_simple": 0.95, "ok_complex": 0.90}
FAILURE_COST = 20.0


def expected(mode, p_complex):
    m = SINGLE if mode == "single" else MULTI
    succ = (1 - p_complex) * m["ok_simple"] + p_complex * m["ok_complex"]
    cost = m["cost"]
    total = cost + (1 - succ) * FAILURE_COST
    return {"succ": succ, "cost": cost, "cost_per_success": cost / succ, "total_cost": total}


def break_even():
    """手算交点：1 + 20*(0.05+0.23p) = 1.8 + 20*(0.05+0.05p) → p = 0.8/3.6。"""
    return 0.8 / 3.6


def sampled(mode, n=200, p_complex=0.3, seed=7):
    """蒙特卡洛抽样：验证解析期望与样本一致，方向不受采样噪声影响。"""
    rng = random.Random(seed)
    m = SINGLE if mode == "single" else MULTI
    ok = 0
    for _ in range(n):
        complex_task = rng.random() < p_complex
        prob = m["ok_complex"] if complex_task else m["ok_simple"]
        ok += rng.random() < prob
    succ = ok / n
    return {"succ": succ, "total_cost": m["cost"] + (1 - succ) * FAILURE_COST}


if __name__ == "__main__":
    # 1) 按任务类型分层：简单任务多 Agent 无质量提升、成本几乎翻倍
    assert MULTI["ok_simple"] == SINGLE["ok_simple"]
    s0, m0 = expected("single", 0.0), expected("multi", 0.0)
    assert m0["total_cost"] > s0["total_cost"]              # 纯简单任务：多 Agent 纯亏
    assert abs(s0["succ"] - 0.95) < 1e-12

    # 2) 复杂任务：多 Agent 成功率 +18 个点，值得
    s1, m1 = expected("single", 1.0), expected("multi", 1.0)
    assert m1["succ"] - s1["succ"] > 0.15
    assert m1["total_cost"] < s1["total_cost"]

    # 3) 只看每成功成本（不算失败代价）：多 Agent 反而"更贵" → 会得出错误结论
    p = 0.30
    s, m = expected("single", p), expected("multi", p)
    assert s["cost_per_success"] < m["cost_per_success"]     # 天真口径：多 Agent 差
    assert m["total_cost"] < s["total_cost"]                 # 含失败代价：多 Agent 好（p=0.3 已过盈亏点）

    # 4) 盈亏平衡点：复杂任务占比低于 22.2% 时多 Agent 不划算
    be = break_even()
    assert abs(be - 0.2222) < 0.001
    assert expected("multi", 0.30)["total_cost"] < expected("single", 0.30)["total_cost"]
    assert expected("multi", 0.10)["total_cost"] > expected("single", 0.10)["total_cost"]
    assert abs(expected("multi", be)["total_cost"] - expected("single", be)["total_cost"]) < 1e-9

    # 5) 失败代价越高，多 Agent 的盈亏点越低（越值得用）
    def be_with_fc(fc):
        # 1 + fc*(0.05+0.23p) = 1.8 + fc*(0.05+0.05p) → p = 0.8/(0.18*fc)
        return 0.8 / (0.18 * fc)
    assert be_with_fc(40.0) < be_with_fc(20.0) < be_with_fc(10.0)

    # 6) 抽样对照：与解析期望一致（误差 < 0.06）
    for mode, e in (("single", s), ("multi", m)):
        smp = sampled(mode, 200, p)
        assert abs(smp["succ"] - e["succ"]) < 0.06, (mode, smp, e)
        assert abs(smp["total_cost"] - e["total_cost"]) < 1.2

    print(f"PASS: p=30% 单 Agent 成功率 {s['succ']:.1%} 含失败代价成本 {s['total_cost']:.2f}；"
          f"多 Agent {m['succ']:.1%} 成本 {m['total_cost']:.2f}；盈亏点 p*={be:.1%}；"
          f"仅看每成功成本单 Agent 更便宜（{s['cost_per_success']:.2f} vs {m['cost_per_success']:.2f}）")
