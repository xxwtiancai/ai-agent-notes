"""
D1 / 02-写入与存储 — 10 条写入判据 + 反例演示
验证："什么值得写进长期记忆"可以是 10 条可执行判据的门禁：来源、时间、稳定性、置信度、
隐私同意、无密钥、去重、冲突处理、重要性、用户可见；每条反例都对应被拒的规则码（02/01、02、06）。
跑法：python deep-dives/D1-记忆系统/code/02_write_policy.py
依赖：仅 Python 标准库
"""
import re

SECRET = re.compile(r"(sk-[A-Za-z0-9]{6,}|password\s*[:=]|密码\s*[:=])")
PII = re.compile(r"(1[3-9]\d{9}|[\w.+-]+@[\w-]+\.[\w.]+)")

RULES = {
    "R1_source": "必须带来源（哪轮对话/哪个工具）",
    "R2_time": "必须带时间戳",
    "R3_not_transient": "一次性/闲聊/临时状态不写",
    "R4_stable": "稳定偏好或事实，不是当下情绪",
    "R5_conf": "置信度 ≥ 0.6",
    "R6_no_secret": "密钥/口令绝不入记忆",
    "R7_pii_consent": "手机号/邮箱等 PII 需用户明确同意",
    "R8_dedup": "与已有记忆重复 → skip 而不是重复写",
    "R9_conflict": "与已有记忆冲突 → 高置信则 update 并标 supersede，低置信则 ask",
    "R10_importance": "重要性 ≥ 0.3 或属于偏好/事实/画像类",
}


def write_gate(mem, existing):
    """返回 (action, failed_rules, note)。action ∈ write / skip / update / ask / reject。"""
    failed = []
    if not mem.get("source"):
        failed.append("R1_source")
    if not mem.get("ts"):
        failed.append("R2_time")
    if mem.get("kind") in ("transient", "small_talk", "scratch"):
        failed.append("R3_not_transient")
    if not mem.get("stable", False):
        failed.append("R4_stable")
    if mem.get("confidence", 0) < 0.6:
        failed.append("R5_conf")
    if SECRET.search(mem.get("text", "")):
        failed.append("R6_no_secret")
    if PII.search(mem.get("text", "")) and not mem.get("user_consent", False):
        failed.append("R7_pii_consent")
    if mem.get("importance", 0) < 0.3 and mem.get("kind") not in ("preference", "fact", "profile"):
        failed.append("R10_importance")
    if failed:
        return "reject", failed, f"拒写：{','.join(failed)}"

    # 去重与冲突在通过硬约束后判定
    for old in existing:
        if old["slot"] == mem["slot"] and old["text"] == mem["text"]:
            return "skip", ["R8_dedup"], "已有相同记忆，跳过"
    for old in existing:
        if old["slot"] == mem["slot"] and old["text"] != mem["text"]:
            if mem["confidence"] > old["confidence"] + 0.1:
                return "update", ["R9_conflict"], f"覆盖旧值（old conf {old['confidence']}）并标 supersede"
            return "ask", ["R9_conflict"], "与旧记忆冲突且置信度不占优 → 向用户确认"
    return "write", [], "写入长期记忆"


def good_mem(**over):
    m = {"slot": "drink", "text": "用户喜欢喝美式咖啡", "kind": "preference", "stable": True,
         "source": "turn:12", "ts": 100, "confidence": 0.9, "importance": 0.7, "user_consent": False}
    m.update(over)
    return m


if __name__ == "__main__":
    EXISTING = [{"slot": "drink", "text": "用户喜欢喝拿铁", "confidence": 0.7}]

    # 1) 正向：满足全部判据 → write；同文本 → skip；高置信冲突 → update；低置信冲突 → ask
    assert write_gate(good_mem(slot="food", text="用户不吃香菜"), EXISTING)[0] == "write"
    assert write_gate(good_mem(text="用户喜欢喝拿铁"), EXISTING)[0] == "skip"
    act, rules, _ = write_gate(good_mem(text="用户喜欢喝美式咖啡"), EXISTING)
    assert act == "update" and rules == ["R9_conflict"]
    act, _, _ = write_gate(good_mem(text="用户可能喜欢茶", confidence=0.65), EXISTING)
    assert act == "ask"

    # 2) 十条反例，逐条命中对应规则码（覆盖 10 条判据）
    negatives = {
        "R1_source": good_mem(source=""),
        "R2_time": good_mem(ts=0),
        "R3_not_transient": good_mem(kind="scratch"),
        "R4_stable": good_mem(stable=False),
        "R5_conf": good_mem(confidence=0.4),
        "R6_no_secret": good_mem(text="用户 API key 是 sk-abcdef123456", kind="fact"),
        "R7_pii_consent": good_mem(text="用户手机 13800000000"),
        "R10_importance": good_mem(importance=0.1, kind="note"),
    }
    for rule, mem in negatives.items():
        act, failed, _ = write_gate(mem, [])
        assert act == "reject" and rule in failed, (rule, act, failed)

    # 3) 允诺边界：PII 已获同意 → 可写（仍会由存储层脱敏）；密钥即使同意也永不入
    ok_pii = good_mem(text="用户邮箱 a@b.com 用于收发票", user_consent=True, slot="invoice")
    assert write_gate(ok_pii, [])[0] == "write"
    secret_ok = good_mem(text="密码: hunter2", user_consent=True, slot="cred")
    assert write_gate(secret_ok, [])[1] == ["R6_no_secret"]

    # 4) 多条同时违反：所有规则码都报出来，便于排查
    bad = good_mem(source="", ts=0, stable=False, confidence=0.1, text="sk-zzzzzz999 用户手机 13800000000")
    act, failed, _ = write_gate(bad, [])
    assert act == "reject" and {"R1_source", "R2_time", "R4_stable", "R5_conf", "R6_no_secret", "R7_pii_consent"} <= set(failed)

    # 5) 判据表完整：10 条规则都有描述、每条反例都有归属
    assert len(RULES) == 10 and all(v for v in RULES.values())
    assert set(negatives) | {"R9_conflict"} <= set(RULES)

    print(f"PASS: 正向 write/skip/update/ask 四分支正确；8 条单反例全部命中规则码；"
          f"多条违规聚合 {len(failed)} 条；R1–R10 全覆盖")
