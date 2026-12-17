"""
M05 / 03-04 — 写入判据（可判定）+ 召回链路（阈值/衰减/防污染）
验证：判据能答「该不该记」；召回不会把无关/过期记忆串进来
跑法：python code/M05/write_recall_policy.py
依赖：标准库
"""
from __future__ import annotations
from datetime import date

# ---------------- 写入判据（8 条，可判定；配反例） ----------------

RULES = [
    ("显式偏好", lambda m: bool(m.get("user_confirmed")) and m.get("about") == "preference"),
    ("稳定事实", lambda m: m.get("stability") == "long" and bool(m.get("user_confirmed"))),
    ("可复用流程", lambda m: m.get("reusable") is True),
    ("跨会话约束", lambda m: m.get("scope") == "project"),
    ("纠错结论", lambda m: m.get("is_correction") is True),
    ("长期目标", lambda m: m.get("scope") == "goal"),
    ("高影响决策", lambda m: m.get("is_decision") is True),
    ("负面偏好", lambda m: m.get("polarity") == "negative" and bool(m.get("user_confirmed"))),
]


def should_write(mem: dict):
    for name, fn in RULES:
        if fn(mem):
            return True, name
    return False, "不满足任何写入判据"


# ---------------- 召回链路 ----------------

MEMORY = [
    {"text": "用户偏好中文回复", "topic": "pref", "ts": "2026-12-01", "confirmed": True},
    {"text": "用户在做退款流程项目", "topic": "refund", "ts": "2026-12-17", "confirmed": True},
    {"text": "用户以前用英文回复", "topic": "pref", "ts": "2025-01-01", "confirmed": False},
]


def _score(mem, query, today=date(2026, 12, 18)) -> float:
    q, t = set(query), set(mem["text"])
    sim = len(q & t) / max(1, len(q | t))
    age = (today - date.fromisoformat(mem["ts"])).days
    decay = 0.5 ** (age / 180)                     # 半衰期 180 天（示意）
    boost = 1.2 if mem.get("confirmed") else 1.0   # 用户确认过的加权
    return sim * decay * boost


def recall(query, threshold=0.12, top_k=2):
    cand = [(_score(m, query), m) for m in MEMORY]
    cand = [c for c in cand if c[0] >= threshold]   # 阈值过滤
    cand.sort(key=lambda x: -x[0])                  # 重排
    return [(round(s, 3), m["text"]) for s, m in cand[:top_k]]


if __name__ == "__main__":
    print("=== 写入判据 ===")
    print("显式偏好 →", should_write({"user_confirmed": True, "about": "preference"}))
    print("寒暄     →", should_write({"text": "今天天气不错"}))
    assert should_write({"text": "今天天气不错"})[0] is False

    print("\n=== 召回（阈值 + 衰减 + 确认加权）===")
    for q in ["用户偏好什么回复", "退款项目进展"]:
        print(f"q={q!r} →", recall(q))

    hits = recall("用户偏好什么回复")
    assert any("中文" in t for _, t in hits)
    # 过期的「英文」偏好不应被召回（时间衰减 + 未确认）
    assert all("英文" not in t for _, t in hits), "过期记忆被召回了！"
    # 无关主题不应串进来
    assert all("退款" not in t for _, t in recall("用户偏好什么回复"))
    print("自测通过：过期与无关记忆都被挡住")
