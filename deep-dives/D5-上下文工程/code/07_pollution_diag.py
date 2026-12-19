"""
D5 / 08-污染诊断 — 构造上下文污染与工具污染，输出可观测信号
验证：污染不是"感觉上下文乱了"，而是有可测信号（约束消失、目标相似度下滑、矛盾累积；
工具输出占比飙升、重复调用）；两类污染的信号不同、处置也不同（开新 session vs 隔离工具）
（08-污染诊断/01、02、05）。
跑法：python deep-dives/D5-上下文工程/code/07_pollution_diag.py
依赖：仅 Python 标准库
"""
TH = {"goal_sim": 0.55, "constraint_ok": 0, "contradiction": 2, "tool_share": 0.45, "tool_repeat": 3}


def diagnose(traj):
    """逐步扫描轨迹，返回 (首个触发步骤, 信号集合, 处置建议)。"""
    signals, first_step, tool_signals = set(), None, set()
    for s in traj:
        now, tool_now = set(), set()
        if not s["constraints_present"]:
            now.add("constraint_lost")
        if s["goal_sim"] < TH["goal_sim"]:
            now.add("goal_drift")
        if s["contradictions"] >= TH["contradiction"]:
            now.add("contradiction")
        if s["tool_share"] >= TH["tool_share"]:
            tool_now.add("tool_noise")
        if s["tool_repeat"] >= TH["tool_repeat"]:
            tool_now.add("tool_loop")
        tool_signals |= tool_now
        signals |= now
        if (now or tool_now) and first_step is None:
            first_step = s["step"]
    is_ctx = bool(signals & {"constraint_lost", "goal_drift", "contradiction"})
    is_tool = bool(tool_signals)
    if is_ctx:
        verdict = "open_new_session"          # 上下文已不可信：隔离重启，只带笔记指针
    elif is_tool:
        verdict = "isolate_tool"              # 上下文干净：把问题工具隔离/降权即可
    else:
        verdict = "continue"
    return {"first_step": first_step, "signals": sorted(signals | tool_signals),
            "type": "context" if is_ctx else ("tool" if is_tool else "clean"), "verdict": verdict}


def clean_traj():
    return [{"step": i, "goal_sim": 0.92 - 0.01 * i, "constraints_present": True,
             "contradictions": 0, "tool_share": 0.18, "tool_repeat": 1} for i in range(1, 9)]


def context_pollution_traj():
    """多轮压缩后约束被裁掉、摘要与目标渐行渐远、事实互相矛盾。"""
    goal = [0.95, 0.88, 0.80, 0.70, 0.62, 0.55, 0.48, 0.41]
    conf = [True, True, True, False, False, False, False, False]
    contra = [0, 0, 1, 1, 2, 2, 3, 3]
    return [{"step": i + 1, "goal_sim": goal[i], "constraints_present": conf[i],
             "contradictions": contra[i], "tool_share": 0.22, "tool_repeat": 1} for i in range(8)]


def tool_pollution_traj():
    """上下文目标清晰，但某工具返回大量无关内容，模型被诱导反复调用它。"""
    share = [0.20, 0.40, 0.62, 0.71, 0.68, 0.66]
    rep = [1, 2, 3, 4, 4, 5]
    return [{"step": i + 1, "goal_sim": 0.90 - 0.01 * i, "constraints_present": True,
             "contradictions": 0, "tool_share": share[i], "tool_repeat": rep[i]} for i in range(6)]


if __name__ == "__main__":
    clean = diagnose(clean_traj())
    ctx = diagnose(context_pollution_traj())
    tool = diagnose(tool_pollution_traj())

    # 1) 干净轨迹：无信号，继续
    assert clean["signals"] == [] and clean["verdict"] == "continue" and clean["type"] == "clean"

    # 2) 上下文污染：第 4 步约束丢失即触发（早于目标漂移的阈值），三类信号齐全
    assert ctx["type"] == "context" and ctx["verdict"] == "open_new_session"
    assert set(ctx["signals"]) == {"constraint_lost", "goal_drift", "contradiction"}
    assert ctx["first_step"] == 4, ctx          # 第 4 步约束消失，此时还来得及止损

    # 3) 工具污染：上下文侧信号为零，工具侧信号先到（第 3 步 share 超线），处置不同
    assert tool["type"] == "tool" and tool["verdict"] == "isolate_tool"
    assert set(tool["signals"]) == {"tool_noise", "tool_loop"}
    assert "constraint_lost" not in tool["signals"] and "goal_drift" not in tool["signals"]
    assert tool["first_step"] == 3, tool

    # 4) 两类污染的区分器：同一套阈值下互不串扰
    assert ctx["signals"] != tool["signals"]
    assert ctx["verdict"] != tool["verdict"]

    # 5) 阈值敏感性：放宽目标阈值到 0.4 会让上下文污染预警晚一步；仍能检出
    old = TH["goal_sim"]; TH["goal_sim"] = 0.4
    late = diagnose(context_pollution_traj())
    TH["goal_sim"] = old
    assert late["first_step"] == 4                  # 约束丢失仍先报
    assert diagnose(clean_traj())["verdict"] == "continue"

    print(f"PASS: 干净→continue；上下文污染→{ctx['verdict']}@{ctx['first_step']} {ctx['signals']}；"
          f"工具污染→{tool['verdict']}@{tool['first_step']} {tool['signals']}")
