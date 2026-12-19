"""
D8 / 01-协作模式与选型 — 五种协作模式各实现一个最小版
验证：Supervisor / Hierarchical / Router / Debate / Pipeline 的结构差异是**调用次数与
控制流形状**，不是名字：Router 只调 1 个 worker，Pipeline 固定阶段有序，Supervisor
按需派发，Hierarchical 多一层管理，Debate 收敛才停（01/01、03、04）。
跑法：python deep-dives/D8-多智能体系统/code/01_patterns.py
依赖：仅 Python 标准库
"""


def worker(skill, task):
    return {"skill": skill, "out": f"{skill}::{task}"}


# 1) Router：一次判断，只调 1 个 worker，无回环
def router(task):
    if "翻译" in task:
        return worker("translator", task), ["router", "translator"]
    if "评审" in task:
        return worker("reviewer", task), ["router", "reviewer"]
    return worker("writer", task), ["router", "writer"]


# 2) Pipeline：固定阶段、顺序依赖，每阶段输出喂给下一阶段
STAGES = ["outline", "draft", "polish"]


def pipeline(task):
    trace, text = [], task
    for st in STAGES:
        text = worker(st, text)["out"]
        trace.append(st)
    return text, ["pipeline"] + trace


# 3) Supervisor：按任务包含的能力按需派发多个 worker，汇总结果
SKILL_HINTS = {"写": "writer", "分析": "analyst", "翻译": "translator"}


def supervisor(task):
    trace, outs = ["supervisor"], []
    for kw, skill in SKILL_HINTS.items():
        if kw in task:
            outs.append(worker(skill, task)["out"])
            trace.append(skill)
    assert outs, "任务没有可派发的能力"
    return " | ".join(outs), trace


# 4) Hierarchical：manager → 两个 team lead → 各自的 worker（比 supervisor 多一层）
def hierarchical(task):
    trace = ["manager"]
    team_a = {"lead": "research_lead", "skill": "research"}
    team_b = {"lead": "translation_lead", "skill": "translator"}
    outs = []
    for team in (team_a, team_b):
        trace.append(team["lead"])
        outs.append(worker(team["skill"], task)["out"])
        trace.append(team["skill"])
    return " | ".join(outs), trace


# 5) Debate：多轮立场更新，收敛（全票同意）或达到轮数上限才停
def debate(question, initial, max_rounds=3):
    votes = list(initial)
    calls, rounds = len(votes), 0
    while len(set(votes)) > 1 and rounds < max_rounds:
        rounds += 1
        # 每轮：看到多数派有"证据"的少数派会改投多数（这里模拟第 1 轮后改票）
        maj = max(set(votes), key=votes.count)
        votes = [maj if i == votes.index(min(set(votes), key=votes.count)) else v for i, v in enumerate(votes)]
        calls += len(votes)
    return votes[0], {"rounds": rounds, "calls": calls, "consensus": len(set(votes)) == 1}


if __name__ == "__main__":
    # Router：恰好 1 个 worker 被调用
    out, tr = router("把这段介绍翻译成英文")
    assert tr == ["router", "translator"] and out["skill"] == "translator"
    assert len(tr) == 2

    # Pipeline：三个阶段严格按序，每级输出进入下一级
    out, tr = pipeline("季度报告")
    assert tr == ["pipeline", "outline", "draft", "polish"]
    assert out == "polish::draft::outline::季度报告"

    # Supervisor：两个能力关键词 → 两个 worker；只含一种能力时只派一个
    out, tr = supervisor("写一份市场分析")
    assert tr == ["supervisor", "writer", "analyst"] and len(out.split(" | ")) == 2
    _, tr1 = supervisor("翻译一段话")
    assert tr1 == ["supervisor", "translator"]

    # Hierarchical：固定多一层管理（manager + 2 leads + 2 workers = 5 次消息级调用）
    out, tr = hierarchical("年度预算")
    assert tr == ["manager", "research_lead", "research", "translation_lead", "translator"]
    assert len(tr) == 5 > len(tr1) + 1

    # Debate：从 1 票反对开始，第 1 轮收敛；调用数 = 每轮参与人数
    ans, info = debate("方案有风险吗", ["yes", "no", "yes"])
    assert ans == "yes" and info["consensus"] and info["rounds"] == 1 and info["calls"] == 3 + 3
    # 一开始就一致 → 0 轮，零额外调用
    ans2, info2 = debate("要不要上线", ["yes", "yes", "yes"])
    assert info2["rounds"] == 0 and info2["calls"] == 3
    # 永远不一致 → 受 max_rounds 限制，不会死循环
    _, capped = debate("x", ["a", "b"], max_rounds=2)
    assert capped["rounds"] <= 2 and capped["calls"] <= 2 + 2 * 2

    print(f"PASS: 五种模式调用结构 router 2 / pipeline 4 / supervisor 3 / hierarchical 5 / "
          f"debate {info['calls']}（{info['rounds']} 轮收敛）")
