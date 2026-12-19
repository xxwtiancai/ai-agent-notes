"""
D4 / 06-告警与SLO — 告警指标与噪声控制
验证：告警规则必须带"持续时间 + 激活态 + 冷却"，否则一次抖动就告警、事故持续期间重复告警
把值班淹没；对比"每个窗口都判阈值"的朴素做法，噪声被压掉而真事故照样报（06-告警与SLO/01、03）。
跑法：python deep-dives/D4-可观测性/code/06_alert.py
依赖：仅 Python 标准库
"""


def gen_series():
    """30 个分钟窗口：t=5 单点抖动；t=10..14 真事故；t=20..22 成本异常。"""
    series = []
    for t in range(30):
        b = {"t": t, "error_rate": 0.01, "cost_per_task": 0.012}
        if t == 5:
            b["error_rate"] = 0.25            # 单点尖刺：不该告警
        if 10 <= t <= 14:
            b["error_rate"] = 0.18            # 持续事故
        if 20 <= t <= 22:
            b["cost_per_task"] = 0.045        # 成本超阈值
        series.append(b)
    return series


RULES = [
    {"name": "high_error_rate", "field": "error_rate", "op": ">", "value": 0.1,
     "for_buckets": 3, "cooldown": 6, "label": True},
    {"name": "cost_spike", "field": "cost_per_task", "op": ">", "value": 0.03,
     "for_buckets": 2, "cooldown": 4, "label": False},
]


def evaluate(series, rules):
    """有状态规则引擎：count 连续满足次数；active 已告警中；last_fired 冷却。"""
    state = {r["name"]: {"count": 0, "active": False, "last_fired": -99} for r in rules}
    alerts, decisions = [], {}          # decisions[name] = 每窗口是否触发
    for b in series:
        for r in rules:
            st = state[r["name"]]
            hit = b[r["field"]] > r["value"]
            decisions.setdefault(r["name"], []).append(hit)
            st["count"] = st["count"] + 1 if hit else 0
            if st["count"] >= r["for_buckets"] and not st["active"]:
                if b["t"] - st["last_fired"] >= r["cooldown"]:
                    alerts.append({"t": b["t"], "rule": r["name"], "value": b[r["field"]]})
                    st["last_fired"] = b["t"]
                st["active"] = True
            if not hit:
                st["active"] = False
    return alerts, state


def naive_alerts(series, rules):
    """反面教材：每个窗口独立判阈值，无持续、无激活态、无冷却。"""
    return [{"t": b["t"], "rule": r["name"]} for b in series for r in rules if b[r["field"]] > r["value"]]


if __name__ == "__main__":
    s = gen_series()
    alerts, state = evaluate(s, RULES)

    # 1) 真事故恰好报两次：error_rate 在 t=12（连续 3 窗后）、cost 在 t=21（连续 2 窗后）
    assert [(a["t"], a["rule"]) for a in alerts] == [(12, "high_error_rate"), (21, "cost_spike")], alerts

    # 2) 单点抖动 t=5 不告警
    assert all(a["rule"] != "high_error_rate" or a["t"] >= 12 for a in alerts)
    assert 5 not in [a["t"] for a in alerts]

    # 3) 事故持续期间（t=12..14）只报一次；恢复后（t=15 复位）再恶化可重新报
    err_alerts = [a for a in alerts if a["rule"] == "high_error_rate"]
    assert len(err_alerts) == 1
    assert state["high_error_rate"]["active"] is False

    # 4) 噪声对比：朴素规则发出 9 条（1 抖动 + 5 事故 + 3 成本），状态机只发 2 条
    naive = naive_alerts(s, RULES)
    assert len(naive) == 9, naive
    assert len(alerts) == 2
    noise_ratio = 1 - len(alerts) / len(naive)
    assert noise_ratio > 0.7

    # 5) 持续条件的作用：把 for_buckets 调到 4 → 2 窗口的成本超线就不报了（漏报代价）
    strict = [dict(r, for_buckets=4) if r["name"] == "cost_spike" else r for r in RULES]
    a2, _ = evaluate(s, strict)
    assert [a["rule"] for a in a2] == ["high_error_rate"]   # cost 只持续 3 窗 → 不满足 4

    # 6) 冷却：事故在 t=2 告警；t=5..7 再次连续 3 窗超线（t=7 该报），但冷却 6 窗未过 → 挡住
    relapsed = [{"t": t, "error_rate": 0.2 if (t < 4 or 5 <= t < 8) else 0.0, "cost_per_task": 0.0}
                for t in range(12)]
    a3, _ = evaluate(relapsed, RULES)
    assert [a["t"] for a in a3] == [2], a3    # t=7 距上次 5 < cooldown 6 → 不重复告警
    print(f"PASS: 状态机告警 {len(alerts)} 条 vs 朴素 {len(naive)} 条（噪声降 {noise_ratio:.0%}）；"
          f"时间点 {[(a['t'], a['rule']) for a in alerts]}")
