"""
D3 / 01-01..04 — 三层指标汇总：结果层 / 过程层 / 成本层
验证：口径固定（成功率、步数、工具成功率、无效循环率、p95 延迟、token、单成功成本）
      且能按类型分组；p95 用 nearest-rank，边界可复算
跑法：python deep-dives/D3-评测体系/code/02_metrics.py
依赖：标准库
"""
import math
from collections import defaultdict

SAMPLE = [
    {"id": "N00", "type": "normal", "success": True,  "steps": 2, "tool_calls": 2, "tool_errors": 1,
     "invalid_loop": False, "tokens": 1000, "cost": 0.01, "latency": 1.0},
    {"id": "N01", "type": "normal", "success": True,  "steps": 4, "tool_calls": 3, "tool_errors": 0,
     "invalid_loop": False, "tokens": 2000, "cost": 0.03, "latency": 4.0},
    {"id": "E00", "type": "edge",   "success": False, "steps": 6, "tool_calls": 3, "tool_errors": 1,
     "invalid_loop": False, "tokens": 3000, "cost": 0.06, "latency": 2.0},
    {"id": "F00", "type": "fail",   "success": False, "steps": 8, "tool_calls": 2, "tool_errors": 0,
     "invalid_loop": True,  "tokens": 4000, "cost": 0.10, "latency": 10.0},
]


def p95(xs: list[float]) -> float:
    """nearest-rank 分位数：p95 对 4 个样本取第 ceil(0.95*4)=4 个（最大值）。"""
    if not xs:
        return 0.0
    s = sorted(xs)
    return s[min(math.ceil(0.95 * len(s)) - 1, len(s) - 1)]


def summarize(rows: list[dict]) -> dict:
    n = len(rows)
    assert n > 0
    succ = [r for r in rows if r["success"]]
    calls = sum(r["tool_calls"] for r in rows)
    errors = sum(r["tool_errors"] for r in rows)
    total_cost = sum(r["cost"] for r in rows)
    result = {
        "n": n,
        "success_rate": round(len(succ) / n, 3),
        "result": "结果层",
    }
    process = {
        "avg_steps": round(sum(r["steps"] for r in rows) / n, 2),
        "tool_success_rate": round(1 - errors / calls, 3) if calls else 1.0,
        "invalid_loop_rate": round(sum(1 for r in rows if r["invalid_loop"]) / n, 3),
        "p95_latency_s": round(p95([r["latency"] for r in rows]), 2),
    }
    cost = {
        "avg_tokens": round(sum(r["tokens"] for r in rows) / n, 1),
        "avg_cost": round(total_cost / n, 4),
        "total_cost": round(total_cost, 4),
        "cost_per_success": round(total_cost / len(succ), 4) if succ else None,
    }
    return {"result": result, "process": process, "cost": cost}


def by_type(rows: list[dict]) -> dict:
    groups = defaultdict(list)
    for r in rows:
        groups[r["type"]].append(r)
    return {t: summarize(rs) for t, rs in sorted(groups.items())}


if __name__ == "__main__":
    s = summarize(SAMPLE)
    assert s["result"]["success_rate"] == 0.5
    assert s["process"] == {"avg_steps": 5.0, "tool_success_rate": 0.8,
                            "invalid_loop_rate": 0.25, "p95_latency_s": 10.0}, s["process"]
    assert s["cost"] == {"avg_tokens": 2500.0, "avg_cost": 0.05,
                         "total_cost": 0.2, "cost_per_success": 0.1}, s["cost"]
    # 失败太多（0 成功）时 cost_per_success 为 None，不假装是 0
    s0 = summarize([dict(SAMPLE[2], cost=0.02)])
    assert s0["result"]["success_rate"] == 0.0 and s0["cost"]["cost_per_success"] is None

    g = by_type(SAMPLE)
    assert g["normal"]["result"]["success_rate"] == 1.0
    assert g["edge"]["result"]["success_rate"] == 0.0 and g["fail"]["result"]["success_rate"] == 0.0
    assert sum(v["result"]["n"] for v in g.values()) == s["result"]["n"]
    assert round(sum(v["cost"]["total_cost"] for v in g.values()), 4) == s["cost"]["total_cost"]

    print("| 层 | 指标 | 值 |")
    print("|---|---|---|")
    for layer, kv in [("结果", s["result"]), ("过程", s["process"]), ("成本", s["cost"])]:
        for k, v in kv.items():
            if k not in ("n", "result", "result", "layer"):
                print(f"| {layer} | {k} | {v} |")
    for t, v in g.items():
        print(f"  {t}: n={v['result']['n']} success={v['result']['success_rate']} "
              f"steps={v['process']['avg_steps']} p95={v['process']['p95_latency_s']}")
    print("结论：三层指标口径固定、可按类型下钻；总成本 = 各类型成本之和 自测通过")
