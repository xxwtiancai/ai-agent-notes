"""
D1 / 03-召回与注入 — query 补全 + 阈值 + 时间衰减 + 防污染
验证：召回不是"向量最近就注入"：先用会话上下文补全指代，再按 相似度×重要性×来源可信×时间衰减
打分过阈值；未验证来源与高相似冲突记忆要被压下去，宁缺毋滥（03/01、02）。
跑法：python deep-dives/D1-记忆系统/code/03_recall_policy.py
依赖：仅 Python 标准库
"""
import hashlib
import math
import re

DIM = 48
THRESHOLD = 0.30
HALF_LIFE_DAYS = 30


def embed(text):
    t = re.sub(r"\s+", "", text.lower())
    v = [0.0] * DIM
    for i in range(len(t) - 1):
        h = int(hashlib.md5(t[i:i + 2].encode()).hexdigest(), 16)
        v[h % DIM] += 1.0
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))


def complete_query(query, session):
    """query 补全：把指代词换成会话里最近出现的实体（"那家店""它""上次那个"）。"""
    if not any(p in query for p in ("它", "那家", "那个", "上次")):
        return query
    last = session.get("last_entity")
    if not last:
        return query
    for p in ("那家店", "它", "那个", "上次那个", "上次"):
        if p in query:
            return query.replace(p, last)
    return query


def recall(query, memories, session, now_day, threshold=None):
    th = THRESHOLD if threshold is None else threshold
    q = complete_query(query, session)
    qv = embed(q)
    scored = []
    for m in memories:
        cos = cosine(qv, embed(m["text"]))
        age_days = max(0, now_day - m["day"])
        decay = 0.5 ** (age_days / HALF_LIFE_DAYS)            # 时间衰减
        trust = m.get("trust", 1.0)                           # 来源可信度（未验证 < 1）
        score = cos * (0.5 + 0.5 * m["importance"]) * trust * (0.4 + 0.6 * decay)
        if m.get("conflicts_with") and not m.get("verified", True):
            score *= 0.5                                      # 未验证且冲突 → 重罚（防污染）
        scored.append((score, m))
    scored.sort(key=lambda x: -x[0])
    passed = [(round(s, 3), m) for s, m in scored if s >= th]
    return {"completed": q, "top": scored[0][0] if scored else 0.0, "injected": [m["text"] for _, m in passed],
            "rejected": [m["text"] for s, m in scored if s < th]}


MEMORIES = [
    {"text": "用户喜欢喝美式咖啡，不加糖", "importance": 0.8, "day": 100, "trust": 1.0},
    {"text": "用户上次提到的餐厅是云海肴", "importance": 0.7, "day": 100, "trust": 1.0},
    {"text": "用户偏好用人民币结算", "importance": 0.6, "day": 20, "trust": 1.0},
    {"text": "用户去年喜欢喝奶茶", "importance": 0.5, "day": 40, "trust": 1.0},          # 较旧 → 衰减到阈值下
    {"text": "网上传闻用户喜欢喝豆浆", "importance": 0.9, "day": 100, "trust": 0.55,
     "verified": False, "conflicts_with": "drink"},                                     # 未验证 → 压分
]

if __name__ == "__main__":
    session = {"last_entity": "云海肴餐厅"}
    now = 100

    # 1) query 补全：指代被替换成会话最近实体
    assert complete_query("那家店的招牌菜是什么", session) == "云海肴餐厅的招牌菜是什么"
    assert complete_query("用户喜欢喝什么", session) == "用户喜欢喝什么"      # 无指代不动

    # 2) 直接命中：喜欢喝什么 → 美式咖啡，高相关且高重要 → 过阈值
    r = recall("用户喜欢喝什么咖啡", MEMORIES, session, now)
    assert any("美式" in x for x in r["injected"]), r
    assert "用户去年喜欢喝奶茶" in r["rejected"]             # 旧偏好被时间衰减压到阈值下

    # 3) 指代消解后才召回：只问"那家店"字面无文档匹配 → 补全后命中云海肴
    r2 = recall("那家店叫什么", MEMORIES, session, now)
    assert r2["completed"] == "云海肴餐厅叫什么" and any("云海肴" in x for x in r2["injected"]), r2

    # 4) 防污染：未验证的"豆浆"相似度与美式相当，但 trust=0.55 且冲突 → 不注入
    r3 = recall("用户喜欢喝什么", MEMORIES, session, now)
    assert not any("豆浆" in x for x in r3["injected"]), r3
    assert any("豆浆" in x for x in r3["rejected"])
    # 对照：若忽略来源可信（trust 全 1）则污染记忆会挤进注入列表（证明是 trust 在拦）
    clean_view = [dict(m, trust=1.0, verified=True, conflicts_with=None) for m in MEMORIES]
    r3b = recall("用户喜欢喝什么", clean_view, session, now)
    assert any("豆浆" in x for x in r3b["injected"])

    # 5) 相关性门槛：毫不相关的问题宁可不召回（injected 为空），避免噪声注入
    r4 = recall("明天北京天气如何", MEMORIES, session, now)
    assert r4["injected"] == [] and r4["top"] < THRESHOLD, r4

    # 6) 阈值行为：把阈值降到 0.15 会注入更多（含过期偏好的低分项），说明阈值是"注入多少"的旋钮
    r5 = recall("用户喜欢喝什么", MEMORIES, session, now, threshold=0.15)
    assert len(r5["injected"]) > len(r3["injected"])
    assert any("奶茶" in x for x in r5["injected"])      # 旧偏好只有放宽阈值才会被注入

    print(f"PASS: 补全后命中云海肴；美式注入、奶茶衰减被拒、豆浆污染被拒（trust 拦截可对照）；"
          f"无关查询零注入 top={r4['top']:.2f}")
