"""
D4 / 02-轨迹Schema与采集 — 最小必要字段 + 全量留存 + 采集侧脱敏
验证：轨迹记录必须字段齐全才能事后归因；失败轨迹不做抽样（全量留存）；
脱敏必须在采集侧完成——落盘前 PII 已变成稳定假名，仍然可关联同意用户（02/01、02、05）。
跑法：python deep-dives/D4-可观测性/code/02_schema.py
依赖：仅 Python 标准库
"""
import hashlib
import re

REQUIRED = {"trace_id", "span_id", "ts", "kind", "name", "status", "latency_ms",
            "model", "input_tokens", "output_tokens", "cost_usd", "app_version", "user_ref"}

PII_PATTERNS = {
    "phone": re.compile(r"1[3-9]\d{9}"),
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "card": re.compile(r"\b\d{16,19}\b"),
    "apikey": re.compile(r"\b(sk|ak)-[A-Za-z0-9]{8,}\b"),
}


def pseudonym(value, salt="collector"):
    """稳定假名：同一敏感值永远映射到同一 token，便于跨轨迹关联但不泄露原文。"""
    return "red_" + hashlib.sha256((salt + value).encode()).hexdigest()[:10]


def sanitize_text(text):
    hits = {}
    for kind, pat in PII_PATTERNS.items():
        def repl(m):
            token = pseudonym(m.group(0))
            hits[kind] = hits.get(kind, 0) + 1
            return token
        text = pat.sub(repl, text)
    return text, hits


def sanitize_record(rec):
    """递归脱敏；命中计数写进 redactions（只留计数，不留原文）。"""
    out = dict(rec)
    hits_total = {}
    for k, v in rec.items():
        if k == "redactions":
            continue
        hits = {}
        if isinstance(v, str):
            out[k], hits = sanitize_text(v)
        elif isinstance(v, dict):
            out[k] = sanitize_record(v)
            hits = out[k].pop("redactions", {})
        for kind, n in hits.items():
            hits_total[kind] = hits_total.get(kind, 0) + n
    if hits_total:
        out["redactions"] = hits_total
    return out


def validate(rec):
    missing = REQUIRED - set(rec)
    if missing:
        raise ValueError(f"缺字段: {sorted(missing)}")
    if rec["kind"] not in ("llm", "tool", "agent", "guard"):
        raise ValueError(f"未知 kind {rec['kind']}")
    if not (0 <= rec["input_tokens"] <= 1_000_000 and rec["latency_ms"] >= 0 and rec["cost_usd"] >= 0):
        raise ValueError("数值越界")
    return True


def make_trace(i, failed=False):
    return {
        "trace_id": f"tr-{i:03d}", "span_id": f"sp-{i:03d}-1", "ts": 1_700_000_000 + i,
        "kind": "llm" if i % 2 else "tool", "name": "tool.get_customer" if i % 2 == 0 else "llm.answer",
        "status": "error" if failed else "ok", "latency_ms": 120 + i * 7,
        "model": "big" if i % 2 else None, "input_tokens": 1200 + i, "output_tokens": 180,
        "cost_usd": round(0.002 + i * 0.0001, 5), "app_version": "2026.12.1", "user_ref": f"u_{i % 7}",
        "payload": {"note": f"客户来电 1380000{i:04d}，邮箱 user{i}@example.com，卡号 622202123456{i:04d}，"
                             f"key sk-{'a' * 8}{i:04d}"},
    }


if __name__ == "__main__":
    # 1) 字段校验：齐全通过；缺任何一个必填字段直接拒收
    ok = make_trace(1)
    assert validate(ok) is True
    bad = dict(ok); bad.pop("cost_usd")
    try:
        validate(bad); raise SystemExit("应拒收缺字段记录")
    except ValueError as e:
        assert "cost_usd" in str(e)

    # 2) 全量留存：200 条轨迹里 20 条失败（10%）——落盘仍是 200 条，失败的全部在
    traces = [make_trace(i, failed=(i % 10 == 0)) for i in range(200)]
    stored = [sanitize_record(t) for t in traces]
    assert len(stored) == 200
    failed = [t for t in stored if t["status"] == "error"]
    assert len(failed) == 20
    assert all(validate(t) for t in stored)

    # 3) 脱敏在采集侧：落盘内容不含任何原始 PII 形态
    blob = repr(stored)
    for pat in PII_PATTERNS.values():
        assert not pat.search(blob), pat.pattern
    assert "13800000001" not in blob and "user1@example.com" not in blob

    # 4) 假名稳定且可关联：同一手机号在两条轨迹里映射一致；不同值映射不同
    r1 = sanitize_record({"span_id": "a", "trace_id": "1", "ts": 0, "kind": "tool", "name": "n",
                          "status": "ok", "latency_ms": 1, "model": None, "input_tokens": 0,
                          "output_tokens": 0, "cost_usd": 0, "app_version": "v", "user_ref": "u",
                          "payload": {"msg": "13800000001"}})
    r2 = sanitize_record(dict(r1, payload={"msg": "call 13800000001"}))
    token = r1["payload"]["msg"]
    assert token in r2["payload"]["msg"] and r2["payload"]["msg"].startswith("call ")
    assert token.startswith("red_") and len(token) == 14
    assert token in r2["payload"]["msg"]
    other, _ = sanitize_text("13800000002")
    assert other != token

    # 5) 脱敏计数留下可观测信号（多少条被脱敏、哪类最多）
    redacted = sum(1 for t in stored if t.get("redactions"))
    assert redacted == 200
    assert sum(t["redactions"]["phone"] for t in stored) == 200

    print(f"PASS: 留存 {len(stored)}/200（失败 {len(failed)} 全留）；PII 检出 {redacted} 条全部假名化；"
          f"假名示例 {token}")
