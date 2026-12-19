"""
D9 / 02-模型路由 — 大小模型路由 + 路由错误的兜底
验证：路由把成本压下来，但"路由错误"才是设计重点——小模型被误派到难任务时必须有
可观测的失败信号并能升级重试，兜底后的成本仍远低于全程大模型（02-模型路由/02、04）。
跑法：python deep-dives/D9-成本与性能/code/02_model_router.py
依赖：仅 Python 标准库
"""
import random

COST = {"small": 0.002, "big": 0.040}       # 单任务平均 USD（示例量级）
THRESHOLD = 0.62


def score(task):
    """把可观测特征（步数/歧义/输出长度）线性组合成复杂度分数并加噪——路由器永远不完美。"""
    return 0.55 * task["steps"] + 0.35 * task["ambiguity"] + 0.10 * task["out_len"] + task["noise"]


def make_tasks(n=400, seed=7):
    rng = random.Random(seed)
    tasks = []
    for i in range(n):
        needs_big = rng.random() < 0.35
        tasks.append({
            "id": i, "needs_big": needs_big,
            "steps": rng.uniform(0, 0.45) if not needs_big else rng.uniform(0.75, 1.0),
            "ambiguity": rng.uniform(0, 0.45) if not needs_big else rng.uniform(0.7, 1.0),
            "out_len": rng.uniform(0, 0.4) if not needs_big else rng.uniform(0.7, 1.0),
            "noise": rng.gauss(0, 0.22),
        })
    return tasks


def run(policy, tasks, seed=11):
    rng = random.Random(seed)
    cost = success = misroutes = recovered = 0.0
    for t in tasks:
        if policy.startswith("always_small"):
            m = "small"
        elif policy == "always_big":
            m = "big"
        else:
            m = "big" if score(t) >= THRESHOLD else "small"

        cost += COST[m]
        if m == "big" or not t["needs_big"]:
            success += 1
            continue
        # 小模型被误派到需要大模型的任务：这次结果质量不合格
        misroutes += 1
        if policy in ("router+fallback", "always_small+fallback"):
            # 兜底：校验器/低置信自检发现问题 → 升级到大模型重试
            if rng.random() < 0.92:
                cost += COST["big"]
                recovered += 1
                success += 1
    n = len(tasks)
    return {"success_rate": success / n, "avg_cost": cost / n,
            "misroutes": int(misroutes), "recovered": int(recovered)}


if __name__ == "__main__":
    tasks = make_tasks()
    small = run("always_small", tasks)
    big = run("always_big", tasks)
    router = run("router", tasks)
    guarded = run("router+fallback", tasks)

    # 1) 质量-成本前沿：always_big 质量最高、成本最贵；always_small 最便宜但质量塌
    assert big["success_rate"] == 1.0
    assert small["success_rate"] < big["success_rate"] - 0.15
    assert small["avg_cost"] < big["avg_cost"] * 0.25

    # 2) 纯路由：确实发生了误派（路由错误不是罕见事件）
    assert router["misroutes"] > 0
    assert router["success_rate"] < big["success_rate"]  # 纯路由质量低于大模型

    # 3) 路由 + 兜底：误派几乎全被救回
    assert guarded["recovered"] / router["misroutes"] > 0.85, guarded
    assert guarded["success_rate"] > big["success_rate"] - 0.02
    # 4) 且成本仍远低于全程大模型
    assert guarded["avg_cost"] < big["avg_cost"] * 0.6, guarded
    assert guarded["avg_cost"] > router["avg_cost"]  # 兜底不是免费的

    # 5) 对照：给 always_small 也装兜底 → 质量追平但成本比纯路由+兜底高/相近，说明路由的价值在省成本
    small_fb = run("always_small+fallback", tasks)
    assert small_fb["success_rate"] > small["success_rate"] + 0.15
    assert small_fb["misroutes"] > guarded["misroutes"]

    print(f"PASS: small {small['success_rate']:.0%}/${small['avg_cost']:.4f} | "
          f"router {router['success_rate']:.0%}/${router['avg_cost']:.4f} | "
          f"router+fallback {guarded['success_rate']:.0%}/${guarded['avg_cost']:.4f} | "
          f"big {big['success_rate']:.0%}/${big['avg_cost']:.4f}")
    print(f"      误派 {router['misroutes']} 例，兜底救回 {guarded['recovered']} 例")
