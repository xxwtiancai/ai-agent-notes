"""
D4 / 03-成本与性能归因 — 按任务 / 用户 / 版本归因，输出最贵环节
验证：同一批记录能按三种维度聚合且总量守恒；能指出"最贵环节"；版本对比能检出
"成本涨了但成功率没涨"的回退（例如缓存失效或循环步数变多）（03-成本与性能归因/01、04）。
跑法：python deep-dives/D4-可观测性/code/03_cost_attribution.py
依赖：仅 Python 标准库
"""
from collections import defaultdict

# 每条 = 一个 span：task/user/version/module + 成本与 token
RECORDS = [
    {"task": "T1", "user": "u1", "ver": "1.0", "module": "planner", "cost": 0.0040, "in": 1200, "cached": 0, "ms": 2100, "ok": True},
    {"task": "T1", "user": "u1", "ver": "1.0", "module": "executor", "cost": 0.0012, "in": 300, "cached": 0, "ms": 700, "ok": True},
    {"task": "T1", "user": "u1", "ver": "1.0", "module": "summarizer", "cost": 0.0006, "in": 150, "cached": 0, "ms": 400, "ok": True},
    {"task": "T2", "user": "u2", "ver": "1.0", "module": "planner", "cost": 0.0042, "in": 1300, "cached": 0, "ms": 2200, "ok": True},
    {"task": "T2", "user": "u2", "ver": "1.0", "module": "executor", "cost": 0.0010, "in": 250, "cached": 0, "ms": 650, "ok": False},
    {"task": "T3", "user": "u1", "ver": "1.1", "module": "planner", "cost": 0.0044, "in": 1300, "cached": 0, "ms": 2300, "ok": True},
    {"task": "T3", "user": "u1", "ver": "1.1", "module": "executor", "cost": 0.0048, "in": 1400, "cached": 0, "ms": 2400, "ok": True},
    {"task": "T3", "user": "u1", "ver": "1.1", "module": "executor", "cost": 0.0049, "in": 1450, "cached": 0, "ms": 2500, "ok": True},
    {"task": "T3", "user": "u1", "ver": "1.1", "module": "summarizer", "cost": 0.0007, "in": 160, "cached": 0, "ms": 450, "ok": True},
    {"task": "T4", "user": "u2", "ver": "1.1", "module": "planner", "cost": 0.0045, "in": 1350, "cached": 0, "ms": 2350, "ok": True},
    {"task": "T4", "user": "u2", "ver": "1.1", "module": "executor", "cost": 0.0047, "in": 1380, "cached": 0, "ms": 2400, "ok": True},
    {"task": "T4", "user": "u2", "ver": "1.1", "module": "executor", "cost": 0.0046, "in": 1360, "cached": 0, "ms": 2380, "ok": False},
    {"task": "T4", "user": "u2", "ver": "1.1", "module": "summarizer", "cost": 0.0006, "in": 150, "cached": 0, "ms": 420, "ok": True},
]


def group(records, key):
    out = defaultdict(float)
    for r in records:
        out[r[key]] += r["cost"]
    return dict(out)


def total(records):
    return round(sum(r["cost"] for r in records), 10)


def top_module(records):
    by = group(records, "module")
    name = max(by, key=by.get)
    return name, by[name], by[name] / total(records)


def version_stats(records):
    """按版本：每成功任务成本、成功率、平均 token、单任务平均步数。"""
    out = {}
    for ver in sorted({r["ver"] for r in records}):
        rows = [r for r in records if r["ver"] == ver]
        tasks = {r["task"] for r in rows}
        ok_tasks = {r["task"] for r in rows if r["ok"]}
        # 一个任务只要有一个 span 失败即认为任务失败（简化：按任务聚合 ok）
        failed_tasks = set()
        for r in rows:
            if not r["ok"]:
                failed_tasks.add(r["task"])
        ok = len(tasks - failed_tasks)
        c = sum(r["cost"] for r in rows)
        out[ver] = {"tasks": len(tasks), "success": ok / len(tasks), "cost": c,
                    "cost_per_success": c / ok if ok else None,
                    "cost_per_task": c / len(tasks),
                    "spans_per_task": len(rows) / len(tasks),
                    "tokens_per_task": sum(r["in"] for r in rows) / len(tasks)}
    return out


if __name__ == "__main__":
    # 1) 总量守恒：三个维度分组合计都等于总额
    tot = total(RECORDS)
    assert abs(sum(group(RECORDS, "task").values()) - tot) < 1e-9
    assert abs(sum(group(RECORDS, "user").values()) - tot) < 1e-9
    assert abs(sum(group(RECORDS, "ver").values()) - tot) < 1e-9
    by_user = group(RECORDS, "user")
    assert by_user["u1"] > by_user["u2"]

    # 2) 最贵环节：executor 占比最大（> 50%）
    name, cost, share = top_module(RECORDS)
    assert name == "executor" and share > 0.5, (name, share)
    assert abs(group(RECORDS, "module")["executor"] - cost) < 1e-12

    # 3) 版本对比：v1.1 每任务成本明显高于 v1.0，但成功率没提升
    vs = version_stats(RECORDS)
    v10, v11 = vs["1.0"], vs["1.1"]
    assert v11["cost_per_task"] > v10["cost_per_task"] * 1.5
    assert v11["spans_per_task"] > v10["spans_per_task"]        # 步数变多
    assert v11["cost_per_success"] > v10["cost_per_success"]    # 每成功成本恶化
    assert v11["success"] <= v10["success"] + 1e-9              # 成功率没变好
    # 归因结论：executor 在 v1.1 平均每个任务 2 个 span（v1.0 是 1 个），多出来的成本来自 executor 重试
    ex_10 = [r for r in RECORDS if r["ver"] == "1.0" and r["module"] == "executor"]
    ex_11 = [r for r in RECORDS if r["ver"] == "1.1" and r["module"] == "executor"]
    assert len(ex_11) / 2 > len(ex_10) / 2
    regress = v11["cost_per_task"] / v10["cost_per_task"] - 1
    assert regress > 0.5

    # 4) 缺失数据不静默：某任务只有失败 span 时 cost_per_success 为 None 而不是除零
    only_fail = [dict(r, ok=False) for r in RECORDS if r["task"] == "T2"]
    s = version_stats(only_fail)
    assert s["1.0"]["cost_per_success"] is None

    print(f"PASS: 总额 ${tot:.4f}；最贵环节 {name} 占 {share:.0%}；v1.0→v1.1 每任务成本 +{regress:.0%}，"
          f"步数 {v10['spans_per_task']:.2f}→{v11['spans_per_task']:.2f}，成功率未涨")
