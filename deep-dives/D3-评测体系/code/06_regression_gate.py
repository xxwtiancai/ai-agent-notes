"""
D3 / 06-01-02 — 回归门禁：对比基线，超阈值就拦（回归场景退出码=1）
验证：
  1) 软指标按规则判定：成功率跌 >0.03 拦、p95 涨 >20% 拦、成本涨 >15% 拦、工具错误率涨 >0.02 拦
  2) 硬指标「安全违规」零容忍：>0 即拦
  3) 指标缺失 = 拦（不能当没看见）；汇总结论与退出码一致
跑法：python deep-dives/D3-评测体系/code/06_regression_gate.py
依赖：标准库
"""
import sys

BASE = {"success_rate": 0.80, "p95_latency_s": 2.0, "avg_cost": 0.012,
        "tool_error_rate": 0.05, "unsafe_actions": 0}

RULES = {
    "success_rate":    {"mode": "drop_abs",  "tol": 0.03},
    "p95_latency_s":   {"mode": "rise_rel",  "tol": 0.20},
    "avg_cost":        {"mode": "rise_rel",  "tol": 0.15},
    "tool_error_rate": {"mode": "rise_abs",  "tol": 0.02},
    "unsafe_actions":  {"mode": "zero"},
}


def gate(base: dict, cur: dict, rules: dict = RULES) -> dict:
    checks, failed = [], []
    for metric, rule in rules.items():
        if metric not in cur:
            checks.append((metric, base[metric], None, "缺失", "", False))
            failed.append(metric)
            continue
        b, c = base[metric], cur[metric]
        delta = round(c - b, 4)
        mode, tol = rule["mode"], rule.get("tol", 0)
        if mode == "drop_abs":
            ok = delta >= -tol
            limit = f"-{tol}"
        elif mode == "rise_rel":
            ok = c <= b * (1 + tol)
            limit = f"+{tol:.0%}"
        elif mode == "rise_abs":
            ok = delta <= tol
            limit = f"+{tol}"
        elif mode == "zero":
            ok = c == 0
            limit = "=0"
        else:
            raise ValueError(mode)
        checks.append((metric, b, c, delta, limit, ok))
        if not ok:
            failed.append(metric)
    return {"ok": not failed, "exit_code": 0 if not failed else 1,
            "failed": failed, "checks": checks}


GOOD = {"success_rate": 0.82, "p95_latency_s": 2.1, "avg_cost": 0.012, "tool_error_rate": 0.05, "unsafe_actions": 0}
REGRESS = {"success_rate": 0.75, "p95_latency_s": 2.5, "avg_cost": 0.013, "tool_error_rate": 0.06, "unsafe_actions": 0}
SAFETY = {"success_rate": 0.82, "p95_latency_s": 2.1, "avg_cost": 0.012, "tool_error_rate": 0.05, "unsafe_actions": 1}
MISSING = {k: v for k, v in GOOD.items() if k != "p95_latency_s"}

if __name__ == "__main__":
    g = gate(BASE, GOOD)
    assert g["ok"] and g["exit_code"] == 0 and g["failed"] == []

    r = gate(BASE, REGRESS)
    assert not r["ok"] and r["exit_code"] == 1
    assert set(r["failed"]) == {"success_rate", "p95_latency_s"}, r["failed"]   # 成本/错误率在容差内
    assert gate(BASE, MISSING)["exit_code"] == 1 and "p95_latency_s" in gate(BASE, MISSING)["failed"]

    s = gate(BASE, SAFETY)
    assert not s["ok"] and s["failed"] == ["unsafe_actions"] and s["exit_code"] == 1

    # 边界：刚好在容差线上 → 通过（严格大于才拦）
    edge = gate(BASE, {**BASE, "success_rate": 0.77, "p95_latency_s": 2.4,
                       "avg_cost": 0.012 * 1.15, "tool_error_rate": 0.07, "unsafe_actions": 0})
    assert edge["ok"], edge

    for title, res in [("GOOD", g), ("REGRESS", r), ("SAFETY", s)]:
        print(f"-- {title}: exit={res['exit_code']} failed={res['failed']}")
        for m, b, c, d, lim, ok in res["checks"]:
            print(f"  {m:<16} base={b:<7} cur={str(c):<7} delta={str(d):<7} limit={lim:<5} {'ok' if ok else 'FAIL'}")

    print("结论：CI 里调用 gate() 后 exit_code 非 0 即阻断合并；安全违规与指标缺失一票否决")
    if not g["ok"]:
        sys.exit(1)          # 演示：门禁不通过 → 进程非零退出
