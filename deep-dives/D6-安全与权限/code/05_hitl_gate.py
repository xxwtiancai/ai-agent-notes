"""
D6 / 03-权限模型 — 审批流与 HITL：高危操作拦截、暂存、恢复
验证：审批不是"弹窗问一句"——高危动作必须被挂起成可持久化的 Pending，未批准前零副作用；
批准后恢复执行且恰好一次（幂等）；拒绝/过期则永不执行（03-权限模型/04、05）。
跑法：python deep-dives/D6-安全与权限/code/05_hitl_gate.py
依赖：仅 Python 标准库
"""
import json
import time

RISK_THRESHOLD_YUAN = 100
HIGH_RISK_TOOLS = {"delete_records", "grant_role"}


def assess(action, now=None):
    """返回 (风险等级, 是否需要人工审批)。规则必须确定性、可测试。"""
    tool, args = action["tool"], action.get("args", {})
    if tool in HIGH_RISK_TOOLS:
        return "high", True
    if tool == "transfer" and args.get("amount", 0) > RISK_THRESHOLD_YUAN:
        return "high", True
    if tool == "transfer":
        return "low", False
    return "low", False


class Gate:
    def __init__(self, ttl_seconds=300):
        self.ttl = ttl_seconds
        self.pending = {}      # id -> {"action", "state", "expire_at"}
        self.executed = []     # 副作用账本：(idempotency_key, action)
        self._seq = 0

    def submit(self, action, now=None):
        now = time.time() if now is None else now
        level, need = assess(action)
        if not need:
            return {"status": "executed", "result": self._execute(action, action.get("idempotency_key"))}
        self._seq += 1
        pid = f"P{self._seq}"
        self.pending[pid] = {"action": action, "state": "pending", "expire_at": now + self.ttl}
        return {"status": "suspended", "pending_id": pid, "level": level}

    def decide(self, pid, approve, now=None):
        now = time.time() if now is None else now
        p = self.pending.get(pid)
        if p is None or p["state"] != "pending":
            return {"status": "ignored", "reason": "not_pending"}
        if now > p["expire_at"]:
            p["state"] = "expired"
            return {"status": "rejected", "reason": "expired"}
        if not approve:
            p["state"] = "rejected"
            return {"status": "rejected", "reason": "human_denied"}
        p["state"] = "approved"
        return {"status": "approved"}

    def resume(self, pid):
        """恢复执行：只有 approved 且未执行过的才能跑；幂等键保证恰好一次。"""
        p = self.pending.get(pid)
        if p is None:
            return {"status": "skipped", "reason": "not_approved"}
        if p["state"] == "done":
            return {"status": "duplicate", "reason": "idempotent"}
        if p["state"] != "approved":
            return {"status": "skipped", "reason": "not_approved"}
        key = p["action"].get("idempotency_key")
        if any(k == key for k, _ in self.executed):
            p["state"] = "done"
            return {"status": "duplicate", "reason": "idempotent"}
        self._execute(p["action"], key)
        p["state"] = "done"
        return {"status": "executed"}

    def _execute(self, action, key):
        self.executed.append((key, action))
        return {"ok": True, "tool": action["tool"], "fee": 0}

    def snapshot(self):
        return json.dumps({"pending": self.pending, "executed": self.executed, "seq": self._seq},
                          ensure_ascii=False)


if __name__ == "__main__":
    gate = Gate(ttl_seconds=300)
    t0 = 1_000_000.0

    # 低风险金额：直接执行
    r = gate.submit({"tool": "transfer", "args": {"amount": 50}, "idempotency_key": "k-low"}, now=t0)
    assert r["status"] == "executed" and len(gate.executed) == 1

    # 500 元：拦截并暂存，零副作用
    r = gate.submit({"tool": "transfer", "args": {"amount": 500}, "idempotency_key": "k-500"}, now=t0)
    assert r["status"] == "suspended" and r["level"] == "high"
    pid = r["pending_id"]
    assert len(gate.executed) == 1  # 还没执行

    # 未批准前 resume 无效
    assert gate.resume(pid)["status"] == "skipped"
    assert len(gate.executed) == 1

    # 暂存可序列化 → 进程重启后恢复
    snap = gate.snapshot()
    gate2 = Gate(ttl_seconds=300)
    data = json.loads(snap)
    gate2.pending, gate2.executed, gate2._seq = data["pending"], data["executed"], data["seq"]
    assert gate2._seq == 1   # 序号也恢复，避免新挂起单号与已存的 P1 撞车

    # 批准 → 恢复执行恰好一次；重复 resume 被幂等挡住
    assert gate2.decide(pid, True, now=t0 + 10)["status"] == "approved"
    assert gate2.resume(pid)["status"] == "executed"
    assert gate2.resume(pid)["status"] == "duplicate"
    assert sum(1 for k, _ in gate2.executed if k == "k-500") == 1

    # 拒绝分支：不产生执行
    r = gate2.submit({"tool": "delete_records", "args": {"table": "orders"}, "idempotency_key": "k-del"}, now=t0)
    pid2 = r["pending_id"]
    assert gate2.decide(pid2, False, now=t0 + 1)["status"] == "rejected"
    assert gate2.resume(pid2)["status"] == "skipped"

    # 过期分支：超过 TTL 的批准也无效
    r = gate2.submit({"tool": "grant_role", "args": {"role": "admin"}, "idempotency_key": "k-grant"}, now=t0)
    pid3 = r["pending_id"]
    assert gate2.decide(pid3, True, now=t0 + 301) == {"status": "rejected", "reason": "expired"}
    assert gate2.resume(pid3)["status"] == "skipped"

    assert [a["tool"] for _, a in gate2.executed] == ["transfer", "transfer"]
    print(f"PASS: 审批挂起-持久化-批准-恢复链路跑通；执行 {len(gate2.executed)} 次（1 低危 + 1 批准）")
