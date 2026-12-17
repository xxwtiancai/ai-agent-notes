"""
M09 / 01-02-12 — 评测最小闭环：20 条评测集 + 三层指标 + 回归门禁
验证：评测集（正常12+边界4+失败4）、结果/过程/成本三层指标、回归门禁
跑法：python code/M09/eval_harness.py
依赖：标准库
"""


def make_dataset():
    """20 条：正常 12 + 边界 4 + 已知失败 4（每条带 holdout 标记）"""
    ds = []
    for i in range(12):
        ds.append({"q": f"正常问题{i}", "expect": "ok", "type": "normal", "holdout": i >= 10})
    for i in range(4):
        ds.append({"q": f"边界问题{i}", "expect": "ok", "type": "edge", "holdout": False})
    for i in range(4):
        ds.append({"q": f"已知失败{i}", "expect": "ok", "type": "fail", "holdout": False})
    return ds


def code_grader(output: str, expect: str) -> bool:
    return expect in output


def run_eval(agent, dataset):
    rows = [agent(c["q"]) for c in dataset]
    n = len(rows)
    passed = sum(code_grader(r["out"], c["expect"]) for r, c in zip(rows, dataset))
    return {
        "结果": {"成功率": round(passed / n, 3)},
        "过程": {"平均步数": round(sum(r["steps"] for r in rows) / n, 1)},
        "成本": {"平均token": round(sum(r["tokens"] for r in rows) / n),
               "平均花费": round(sum(r["cost"] for r in rows) / n, 4)},
    }


def regression_gate(baseline: float, current: float, drop: float = 0.05) -> str:
    return f"❌ 回归：{baseline} → {current}" if current < baseline - drop else f"✅ 通过：{baseline} → {current}"


if __name__ == "__main__":
    ds = make_dataset()
    good = lambda q: {"out": "ok", "steps": 2, "tokens": 600, "cost": 0.01}
    report = run_eval(good, ds)
    print("评测集条数:", len(ds), "| hold-out 条数:", sum(c["holdout"] for c in ds))
    print("三层指标:", report)
    base = report["结果"]["成功率"]

    bad = lambda q: {"out": "wrong", "steps": 4, "tokens": 1500, "cost": 0.03}
    cur = run_eval(bad, ds)["结果"]["成功率"]
    print(regression_gate(base, cur))
    assert len(ds) == 20 and base == 1.0 and "回归" in regression_gate(base, cur)
    print("自测通过：评测集 + 三层指标 + 回归门禁")
