"""
D8 / 05-一致性与冲突处理 — 结论不一致的处理（投票 / 仲裁 / 辩论）
验证：三个机制各治一种病：独立错误靠多数投票；平票靠置信度仲裁（不瞎选）；同源偏差
（多数一起错）只能靠带证据的辩论翻盘——投票治不了相关错误（05/01、03、05）。
跑法：python deep-dives/D8-多智能体系统/code/05_conflict.py
依赖：仅 Python 标准库
"""
from collections import Counter


def majority(votes):
    """多数票；平票返回 None（必须转仲裁，不能默认取第一个）。"""
    c = Counter(votes).most_common()
    if len(c) > 1 and c[0][1] == c[1][1]:
        return None
    return c[0][0]


def arbitrate(proposals):
    """仲裁：置信度明显更高者胜；置信度打平 → 返回 uncertain，交人工/转辩论。"""
    ranked = sorted(proposals, key=lambda p: -p["confidence"])
    if abs(ranked[0]["confidence"] - ranked[1]["confidence"]) < 0.05:
        return None
    return ranked[0]["answer"]


def debate(agents, max_rounds=3):
    """agents: [{"answer","confidence","evidence"}]。有强证据者会说服置信度更低的同伴。"""
    agents = [dict(a) for a in agents]
    for rnd in range(1, max_rounds + 1):
        if len({a["answer"] for a in agents}) == 1:
            return {"answer": agents[0]["answer"], "rounds": rnd - 1, "consensus": True}
        best = max(agents, key=lambda a: (a["evidence"], a["confidence"]))
        for a in agents:
            if a["answer"] != best["answer"] and (best["evidence"] > a["confidence"] + 0.1):
                a["answer"] = best["answer"]          # 被证据说服而改票
        if len({a["answer"] for a in agents}) == 1:
            return {"answer": agents[0]["answer"], "rounds": rnd, "consensus": True}
    return {"answer": majority([a["answer"] for a in agents]), "rounds": max_rounds,
            "consensus": len({a["answer"] for a in agents}) == 1}


if __name__ == "__main__":
    truth = ["A", "B", "C", "D", "E"]
    # 5 个问题 × 3 个 Agent：每个 Agent 恰好错一个不同的问题（错误相互独立）
    table = [
        ["A", "E", "C", "D", "E"],   # agent-1 错第 2 题（真值 B）
        ["A", "B", "A", "D", "E"],   # agent-2 错第 3 题（真值 C）
        ["A", "B", "C", "D", "E"],   # agent-3 全对
    ]
    votes_ok = [majority([table[i][j] for i in range(3)]) for j in range(5)]
    # 1) 独立错误：每题多数票都正确
    assert votes_ok == truth, votes_ok
    single_acc = min(sum(1 for i in range(5) if table[k][i] == truth[i]) for k in range(3)) / 5
    assert single_acc == 4 / 5 and 1.0 > single_acc

    # 2) 平票：2 个 Agent 各执一词 → majority 返回 None，转仲裁
    assert majority(["A", "B"]) is None
    # 仲裁：置信度差明显 → 选高置信；几乎打平 → 返回 None 送人工
    assert arbitrate([{"answer": "A", "confidence": 0.92}, {"answer": "B", "confidence": 0.55}]) == "A"
    assert arbitrate([{"answer": "A", "confidence": 0.71}, {"answer": "B", "confidence": 0.69}]) is None

    # 3) 相关错误（同源偏差）：三个 Agent 共享同一错误先验 → 投票也救不了
    wrong_majority = ["B", "B", "C"]                     # 真值是 A
    assert majority(wrong_majority) == "B" and majority(wrong_majority) != "A"

    # 4) 辩论：唯一正确的 Agent 带来证据 0.9，另两人置信度 0.6 → 第 1 轮全员改票
    agents = [
        {"answer": "A", "confidence": 0.60, "evidence": 0.0},
        {"answer": "A", "confidence": 0.60, "evidence": 0.0},
        {"answer": "C", "confidence": 0.60, "evidence": 0.9},
    ]
    d = debate(agents)
    assert d["consensus"] and d["rounds"] == 1 and d["answer"] == "C"   # 辩论收敛到"有证据"的那个答案
    # 证据不够强（0.62 没超过 0.6+0.1）→ 说服失败，辩论走满轮数仍无共识，但不会死循环
    weak = [{"answer": "A", "confidence": 0.60, "evidence": 0.0},
            {"answer": "A", "confidence": 0.60, "evidence": 0.0},
            {"answer": "C", "confidence": 0.60, "evidence": 0.62}]
    dw = debate(weak, max_rounds=3)
    assert dw["rounds"] == 3 and not dw["consensus"]
    # 已经一致 → 0 轮
    assert debate([{"answer": "A", "confidence": 1, "evidence": 1}] * 3)["rounds"] == 0

    # 5) 三种机制的选择条件总结
    assert majority(["A", "A", "B"]) == "A"               # 多数明确 → 投票
    assert arbitrate([{"answer": "A", "confidence": 0.9}, {"answer": "B", "confidence": 0.5}]) == "A"  # 平票 → 仲裁
    assert debate(agents)["answer"] == "C"                # 多数错 + 有证据 → 辩论
    print(f"PASS: 独立错误 投票 5/5（单 Agent {single_acc:.0%}）；平票→仲裁/送人工；"
          f"相关错误投票失败（得 B）；辩论 1 轮翻盘")
