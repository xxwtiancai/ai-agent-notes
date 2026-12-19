"""
D4 / 04-失败分类学与定位手册 — 五类失败分类器 + 定位手册速查表
验证：失败可以只凭可观测字段（不含人工阅读日志）归到五类；每类都配"看什么字段、
第一步查什么"的定位动作；最大的失败簇决定下一步优化对象（04-失败分类学/01、02、07）。
跑法：python deep-dives/D4-可观测性/code/04_failure_taxonomy.py
依赖：仅 Python 标准库
"""
# 五类失败 + ok；每类对应手册条目：(先看字段, 第一步动作, 常见根因)
PLAYBOOK = {
    "model_reasoning": (["step", "model", "answer_check"], "用同一 prompt 重放该步看是否稳定错", "模型能力/推理错误"),
    "context_drift": (["constraints_pinned", "compress_at", "goal_check"], "核对压缩/摘要后关键约束是否还在", "压缩丢约束或目标漂移"),
    "tool_error": (["tool", "status", "retry_count"], "看工具错误码分布与重试是否耗尽", "工具/依赖故障或重试策略不足"),
    "permission": (["guard_decision", "scope", "policy_rule"], "确认被哪条权限规则拦下、是否误拦", "最小权限过紧或越权尝试"),
    "logic_loop": (["step", "signature_hash", "similarity"], "画相似度曲线找停滞点", "循环守卫缺失或阈值过松"),
    "unclassified": (["raw_span_dump", "signals", "trace_id"], "拉完整轨迹人工判读并补一条分类规则", "新失败模式或采集字段缺失"),
    "ok": ([], "-", "-"),
}


def classify(trace):
    """只看结构化字段，确定性规则，从高优先级到低优先级。"""
    if trace.get("guard_decision") in ("deny", "escalation"):
        return "permission"
    if trace.get("status") == "success":
        return "ok"
    if trace.get("tool_status") in ("timeout", "error", "invalid_args") or (trace.get("retry_count", 0) >= 2 and trace.get("tool_status") != "ok"):
        return "tool_error"
    if trace.get("loop_guard_triggered") or trace.get("similarity", 0) >= 0.9 and trace.get("stalled", False):
        return "logic_loop"
    if trace.get("constraints_lost") or trace.get("goal_drifted"):
        return "context_drift"
    if trace.get("validation_failed") or trace.get("model_self_flag"):
        return "model_reasoning"
    return "unclassified"


def summarize(classes):
    total = sum(v for k, v in classes.items() if k not in ("ok", "unclassified"))
    out = {k: (v, v / total) for k, v in classes.items() if k not in ("ok", "unclassified") and v}
    return {"failed": total, "dist": sorted(out.items(), key=lambda kv: -kv[1][0]), "unclassified":
            classes.get("unclassified", 0)}


TRACES = [
    {"id": "a", "status": "success"},
    {"id": "b", "status": "failed", "guard_decision": "escalation", "scope": "refund:write"},
    {"id": "c", "status": "failed", "tool": "search", "tool_status": "timeout", "retry_count": 2},
    {"id": "d", "status": "failed", "tool": "search", "retry_count": 0, "tool_status": "error"},
    {"id": "e", "status": "failed", "loop_guard_triggered": True, "stalled": True, "similarity": 0.93},
    {"id": "f", "status": "failed", "similarity": 0.96, "stalled": True, "loop_guard_triggered": False},
    {"id": "g", "status": "failed", "constraints_lost": True, "compress_at": 0.8},
    {"id": "h", "status": "failed", "goal_drifted": True},
    {"id": "i", "status": "failed", "validation_failed": True, "model_self_flag": True},
    {"id": "j", "status": "failed", "loop_guard_triggered": True},
    {"id": "k", "status": "failed"},
    {"id": "l", "status": "failed", "tool": "pay", "tool_status": "ok", "retry_count": 3},
]


if __name__ == "__main__":
    result = [(t["id"], classify(t)) for t in TRACES]
    labels = dict(result)

    # 1) 每类都能从字段判出；成功样本不被误判
    assert labels["a"] == "ok"
    assert labels["b"] == "permission"
    assert labels["c"] == "tool_error" and labels["d"] == "tool_error"
    assert labels["e"] == "logic_loop" and labels["f"] == "logic_loop"
    assert labels["g"] == "context_drift" and labels["h"] == "context_drift"
    assert labels["i"] == "model_reasoning"
    # 边界：guard 触发但无停滞信号 → 仍是逻辑循环（守卫拦下即归 loop）；只有失败无字段 → unclassified
    assert labels["j"] == "logic_loop"
    assert labels["k"] == "unclassified"
    # 重试 3 次但最终 tool_status=ok → 不算工具失败（不能把已恢复的当失败）
    assert labels["l"] != "tool_error"

    # 2) 分布：最大簇可被识别（这里是 tool_error: 2 条）
    from collections import Counter
    cnt = Counter(labels.values())
    s = summarize(dict(cnt))
    assert s["failed"] == 9, s
    assert s["dist"][0][0] == "logic_loop" and s["dist"][0][1][0] == 3, s["dist"]

    # 3) 每条非 ok 的都有手册条目；手册字段非空、动作可执行
    for cls in [c for c in set(labels.values()) if c != "ok"]:
        fields, action, _ = PLAYBOOK[cls]
        assert len(fields) >= 3 and len(action) > 5, cls

    # 4) 分类器优先级：同时多个信号时，权限 > 工具 > 循环 > 漂移 > 模型
    all_signals = {"status": "failed", "guard_decision": "deny", "tool_status": "error",
                   "loop_guard_triggered": True, "constraints_lost": True, "validation_failed": True}
    assert classify(all_signals) == "permission"
    assert classify(dict(all_signals, guard_decision="allow")) == "tool_error"
    assert classify({"status": "failed", "loop_guard_triggered": True, "constraints_lost": True}) == "logic_loop"
    assert classify({"status": "failed", "constraints_lost": True, "validation_failed": True}) == "context_drift"

    # 5) unclassified 必须显式暴露而不是被摊进某一类
    assert s["unclassified"] == 2   # k 无信号 + l 名义失败但工具已恢复且无其他信号

    top = s["dist"][0]
    print(f"PASS: 失败 {s['failed']} 条，最大簇 {top[0]} {top[1][0]} 条占 {top[1][1]:.0%}；"
          f"unclassified={s['unclassified']}；分布 {[(k, v) for k, v in s['dist']]}")
