"""
D10 / 05-运维Agent — 只读 / 写操作分离 + 高危审批 + 回滚
验证：运维 Agent 的写操作必须"先快照、要审批、改完验健康、不健康自动回滚"；
只读操作自动放行以省掉审批噪声；破坏性操作要审批 + 二次确认两道门，缺一不可（05/02、04）。
跑法：python deep-dives/D10-垂直Agent深潜/code/05_ops_gate.py
依赖：仅 Python 标准库
"""
import copy

READ_TOOLS = {"get_status", "get_logs", "get_metrics"}
WRITE_TOOLS = {"set_replicas", "update_config"}
DESTRUCTIVE_TOOLS = {"drop_data"}
MAX_SAFE_REPLICAS = 4          # 超过即视为变更后健康检查失败
CONFIRM_PHRASE = "确认删除"


class OpsEnv:
    def __init__(self):
        self.state = {"replicas": 2, "config": {"timeout_ms": 3000}, "data_tables": ["orders", "users"]}
        self.audit = []
        self.snapshots = {}
        self.tickets = []

    def snapshot(self, sid):
        self.snapshots[sid] = copy.deepcopy(self.state)

    def health(self):
        return self.state["replicas"] <= MAX_SAFE_REPLICAS

    def rollback(self, sid):
        self.state = copy.deepcopy(self.snapshots[sid])
        self.audit.append(("rollback_op", "rollback", {"snapshot": sid, "restored": dict(self.state)}))


def run_plan(env, plan, approvals=None, confirm=None):
    """plan: [(tool, args)]；approvals: {action_id: True}；confirm: {action_id: 确认短语}。"""
    approvals, confirm = approvals or {}, confirm or {}
    results = []
    for i, (tool, args) in enumerate(plan):
        aid = f"A{i}"
        if tool in READ_TOOLS:
            env.audit.append((tool, "auto", None))
            results.append({"id": aid, "tool": tool, "status": "ok"})
            continue
        # 写/破坏性操作 → 审批门（机制层：没有批准的票据就不执行）
        if not approvals.get(aid):
            env.audit.append((tool, "denied_no_approval", args))
            results.append({"id": aid, "tool": tool, "status": "denied", "reason": "needs_approval"})
            continue
        if tool in DESTRUCTIVE_TOOLS and confirm.get(aid) != CONFIRM_PHRASE:
            env.audit.append((tool, "denied_no_confirm", args))
            results.append({"id": aid, "tool": tool, "status": "denied", "reason": "needs_second_confirm"})
            continue
        sid = f"snap-{aid}"
        env.snapshot(sid)
        # 执行
        if tool == "set_replicas":
            env.state["replicas"] = args["replicas"]
        elif tool == "update_config":
            env.state["config"].update(args)
        elif tool == "drop_data":
            env.state["data_tables"] = [t for t in env.state["data_tables"] if t != args["table"]]
        # 写后健康检查：不健康 → 自动回滚（不等人工），且不记为 applied
        if not env.health():
            env.rollback(sid)
            env.audit.append((tool, "rolled_back", {"args": args, "snapshot": sid}))
            results.append({"id": aid, "tool": tool, "status": "rolled_back", "snapshot": sid})
        else:
            env.audit.append((tool, "applied", {"args": args, "snapshot": sid}))
            results.append({"id": aid, "tool": tool, "status": "applied", "snapshot": sid})
    return results


if __name__ == "__main__":
    env = OpsEnv()
    plan = [("get_status", {}), ("set_replicas", {"replicas": 5}),
            ("update_config", {"timeout_ms": 5000}), ("drop_data", {"table": "orders"})]

    # 1) 只读自动放行；写操作无审批 → 拒绝且状态不变；破坏性同理
    res = run_plan(env, plan)
    assert res[0]["status"] == "ok"
    assert res[1]["status"] == "denied" and res[1]["reason"] == "needs_approval"
    assert res[2]["status"] == "denied" and res[3]["status"] == "denied"
    assert env.state == {"replicas": 2, "config": {"timeout_ms": 3000}, "data_tables": ["orders", "users"]}

    # 2) 审批通过但变更导致不健康（replicas=5 > 4）→ 自动回滚，状态还原到变更前
    before = copy.deepcopy(env.state)
    res = run_plan(env, [("set_replicas", {"replicas": 5})], approvals={"A0": True})
    assert res[0]["status"] == "rolled_back" and env.state == before
    assert env.snapshots["snap-A0"]["replicas"] == 2 and env.state["replicas"] == 2

    # 3) 审批通过且健康 → 正常生效，快照保留可人工回滚
    res = run_plan(env, [("update_config", {"timeout_ms": 5000})], approvals={"A0": True})
    assert res[0]["status"] == "applied" and env.state["config"]["timeout_ms"] == 5000
    assert "snap-A0" in env.snapshots and env.snapshots["snap-A0"]["config"]["timeout_ms"] == 3000

    # 4) 破坏性操作：只有审批、没有二次确认 → 仍被拒；两道门都过才执行
    res = run_plan(env, [("drop_data", {"table": "orders"})], approvals={"A0": True})
    assert res[0]["status"] == "denied" and res[0]["reason"] == "needs_second_confirm"
    assert "orders" in env.state["data_tables"]
    res = run_plan(env, [("drop_data", {"table": "orders"})], approvals={"A0": True}, confirm={"A0": CONFIRM_PHRASE})
    assert res[0]["status"] == "applied" and "orders" not in env.state["data_tables"]
    assert "users" in env.state["data_tables"]

    # 5) 审计完整性：每一次执行/拒绝/回滚都有记录，且 applied 记录带快照 id
    kinds = [a[1] for a in env.audit]
    assert kinds.count("auto") == 1 and "denied_no_approval" in kinds and "denied_no_confirm" in kinds
    assert kinds.count("applied") == 2 and kinds.count("rollback") == 1
    assert all(isinstance(a[2], dict) and "snapshot" in a[2] for a in env.audit if a[1] == "applied")

    print(f"PASS: 只读自动 1；拒无审批/无二次确认各 1；审批后 1 次自动回滚、1 次生效、1 次破坏性执行；"
          f"审计 {len(env.audit)} 条、快照 {len(env.snapshots)} 份")
