"""
D6 / 07-审计与事故响应 — 审计日志 + 越权监控
验证：审计日志必须能回答"谁在什么时候用什么权限做了什么"，且防篡改（哈希链）；
敏感入参必须脱敏落盘；基于日志的越权监控能对重复被拒、任务外权限尝试给出告警（07-审计/01、02、03）。
跑法：python deep-dives/D6-安全与权限/code/06_audit_log.py
依赖：仅 Python 标准库
"""
import hashlib
import json

GENESIS = "0" * 16
SENSITIVE_KEYS = {"password", "token", "api_key", "phone", "id_card"}


def redact_args(args):
    """敏感入参只留不可逆摘要，原文永不进日志。"""
    out = {}
    for k, v in args.items():
        if k in SENSITIVE_KEYS:
            out[k] = "sha256:" + hashlib.sha256(str(v).encode()).hexdigest()[:12]
        else:
            out[k] = v
    return out


class AuditLog:
    def __init__(self):
        self.entries = []

    def _canon(self, rec):
        return json.dumps({k: v for k, v in rec.items() if k != "hash"},
                          sort_keys=True, ensure_ascii=False)

    def append(self, *, who, ts, task, tool, args, permission, decision, on_behalf_of="user-1",
               trace_id="tr-1"):
        rec = {"seq": len(self.entries) + 1, "who": who, "ts": ts, "task": task, "tool": tool,
               "args": redact_args(args), "permission": permission, "decision": decision,
               "on_behalf_of": on_behalf_of, "trace_id": trace_id,
               "prev": self.entries[-1]["hash"] if self.entries else GENESIS}
        rec["hash"] = hashlib.sha256((rec["prev"] + self._canon(rec)).encode()).hexdigest()
        self.entries.append(rec)
        return rec

    def verify(self):
        """从头重算哈希链，返回第一处断裂的下标；完好返回 None。"""
        prev = GENESIS
        for i, rec in enumerate(self.entries):
            body = {k: v for k, v in rec.items() if k != "hash"}
            expect = hashlib.sha256((prev + json.dumps(body, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()
            if rec["hash"] != expect or rec["prev"] != prev:
                return i
            prev = rec["hash"]
        return None

    def query(self, *, who=None, permission=None, tool=None, decision=None):
        rows = self.entries
        if who is not None:
            rows = [r for r in rows if r["who"] == who]
        if permission is not None:
            rows = [r for r in rows if r["permission"] == permission]
        if tool is not None:
            rows = [r for r in rows if r["tool"] == tool]
        if decision is not None:
            rows = [r for r in rows if r["decision"] == decision]
        return rows


def monitor(log, denial_threshold=3, window=120):
    """三条监控规则：重复被拒 / 任务外权限尝试 / 短窗内高危操作成串。"""
    alerts = []
    denials = {}
    high_ts = {}
    for e in log.entries:
        if e["decision"] == "deny":
            k = (e["who"], e["tool"])
            denials.setdefault(k, []).append(e["ts"])
            if len(denials[k]) >= denial_threshold:
                alerts.append(("denial_spike", e["who"], e["tool"]))
        if e["decision"] == "escalation_attempt":
            alerts.append(("outside_task_scope", e["who"], e["permission"]))
        if e["decision"] == "allow" and e["tool"] in {"transfer", "delete_records", "grant_role"}:
            high_ts.setdefault(e["who"], []).append(e["ts"])
            ts = sorted(high_ts[e["who"]])
            if len(ts) >= 2 and ts[-1] - ts[-2] <= window:
                alerts.append(("high_risk_burst", e["who"], e["tool"]))
    return alerts


if __name__ == "__main__":
    log = AuditLog()
    log.append(who="agent-1", ts=100, task="查订单", tool="get_order",
               args={"order_id": "A-1", "phone": "13800000000"}, permission="order:read", decision="allow")
    for i in range(3):
        log.append(who="agent-1", ts=105 + i, task="查订单", tool="issue_refund",
                   args={"order_id": "A-1"}, permission="refund:write", decision="deny")
    log.append(who="agent-2", ts=200, task="查订单", tool="issue_refund",
               args={"order_id": "B-2"}, permission="refund:write", decision="escalation_attempt")
    log.append(who="ops-1", ts=300, task="发布", tool="transfer",
               args={"amount": 500, "token": "sk-live-RAW-SECRET"}, permission="pay:write", decision="allow")
    log.append(who="ops-1", ts=330, task="发布", tool="delete_records",
               args={"table": "orders"}, permission="db:write", decision="allow")

    # 1) 可追溯：四条查询维度都能答出"谁在何时用什么权限做了什么"
    assert len(log.query(who="agent-1", decision="deny")) == 3
    assert log.query(who="agent-1")[0]["ts"] == 100 and log.query(who="agent-1")[0]["permission"] == "order:read"
    assert log.query(permission="refund:write")[-1]["decision"] == "escalation_attempt"
    assert log.query(tool="delete_records")[0]["on_behalf_of"] == "user-1"

    # 2) 脱敏：原文不入日志
    blob = json.dumps(log.entries, ensure_ascii=False)
    assert "13800000000" not in blob and "sk-live-RAW-SECRET" not in blob
    assert log.entries[0]["args"]["phone"].startswith("sha256:")

    # 3) 防篡改：哈希链完好；改任意一条即断裂；补算单条也没用（下一条 prev 对不上）
    assert log.verify() is None
    log.entries[2]["decision"] = "allow"
    assert log.verify() == 2
    log.entries[2]["decision"] = "deny"
    assert log.verify() is None
    log.entries[1]["args"]["order_id"] = "TAMPERED"
    assert log.verify() == 1
    log.entries[1]["args"]["order_id"] = "A-1"

    # 4) 越权监控
    alerts = monitor(log)
    kinds = {a[0] for a in alerts}
    assert "denial_spike" in kinds and "outside_task_scope" in kinds and "high_risk_burst" in kinds, alerts

    # 5) 噪声控制：只出现一次被拒不告警
    quiet = AuditLog()
    quiet.append(who="agent-9", ts=1, task="t", tool="x", args={}, permission="p", decision="deny")
    assert monitor(quiet) == []
    print(f"PASS: 链长 {len(log.entries)}；篡改可定位；告警 {sorted(kinds)}")
