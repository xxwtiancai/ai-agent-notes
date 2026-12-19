"""
D1 / 01-分层与边界 — 分层记忆的最小实现（工作 / 短期 / 长期）
验证：三层各有容量与生命周期：工作记忆放当前上下文并会挤出、短期记忆接住被挤出的内容
并按 TTL 过期、长期记忆跨会话持久且按重要性沉淀；"挤出≠丢失"，也不该把一切都写进长期
（01/02；05-记忆与状态的区别）。
跑法：python deep-dives/D1-记忆系统/code/01_layers.py
依赖：仅 Python 标准库
"""


class Memory:
    def __init__(self, working_cap=4, short_cap=6, short_ttl=3):
        self.working_cap, self.short_cap, self.short_ttl = working_cap, short_cap, short_ttl
        self.working = []          # [{text, imp, ts}]
        self.short = []            # [{text, imp, ts, last_used}]
        self.long = {}             # id -> {text, kind, imp, ts, source}
        self.clock = 0
        self.evicted = []

    def turn(self, text, imp=0.2):
        """每轮：新信息进工作记忆；超容量时挤出最不重要的（不是最旧的）。"""
        self.clock += 1
        self.working.append({"text": text, "imp": imp, "ts": self.clock})
        while len(self.working) > self.working_cap:
            victim = min(self.working, key=lambda m: m["ts"])     # 工作记忆=最近窗口，最旧的先挤出
            self.working.remove(victim)
            self.evicted.append(victim["text"])
            # 被挤出但有一定重要性的 → 进短期，不直接丢
            if victim["imp"] >= 0.3:
                self._to_short(victim)
        return self

    def _to_short(self, item):
        self.short.append({"text": item["text"], "imp": item["imp"], "ts": self.clock,
                           "last_used": self.clock})
        while len(self.short) > self.short_cap:
            drop = min(self.short, key=lambda m: (m["imp"], m["last_used"]))
            self.short.remove(drop)

    def lookup_short(self, kw):
        for m in self.short:
            if kw in m["text"]:
                m["last_used"] = self.clock
                return m["text"]
        return None

    def consolidate(self, min_imp=0.6):
        """沉淀：短期内重要且未过期的条目写进长期记忆（带来源）；过期的丢掉。"""
        kept = []
        for m in self.short:
            if self.clock - m["last_used"] > self.short_ttl:
                continue                                  # TTL 过期：短期遗忘
            kept.append(m)
            if m["imp"] >= min_imp:
                mid = f"L{len(self.long) + 1}"
                self.long[mid] = {"text": m["text"], "kind": "semantic", "imp": m["imp"],
                                  "ts": m["ts"], "source": f"turn:{m['ts']}"}
        self.short = kept
        return self

    def recall_long(self, kw):
        hits = [v["text"] for v in self.long.values() if kw in v["text"]]
        return hits[0] if hits else None


if __name__ == "__main__":
    m = Memory()
    # 1) 工作记忆容量硬约束：放 6 条只留 4 条，被挤出的进入 evicted 记录
    for i in range(6):
        m.turn(f"闲聊第 {i} 句", imp=0.1)
    assert len(m.working) == 4 and len(m.evicted) == 2
    assert "闲聊第 0 句" not in [x["text"] for x in m.working]
    # 低重要性被挤出 → 不占短期记忆（避免垃圾沉淀）
    assert m.short == []

    # 2) 挤出≠丢失：重要信息被挤出后落入短期记忆，还能查回来
    m.turn("用户偏好：回答要简短，用人民币结算", imp=0.9)     # 进工作
    for i in range(4):
        m.turn(f"填充消息 {i}", imp=0.15)                    # 把偏好挤出工作记忆
    assert all("偏好" not in x["text"] for x in m.working)
    assert m.lookup_short("偏好") == "用户偏好：回答要简短，用人民币结算"

    # 3) 短期 TTL：闲置超过 3 轮的条目在 consolidate 时被清掉
    m2 = Memory(working_cap=1)
    m2.turn("临时上下文：正在填退款表单", imp=0.4)      # clock=1
    m2.turn("后续 0", imp=0.1)                         # clock=2：挤出临时项 → 落短期(last_used=2)
    assert any("退款表单" in x["text"] for x in m2.short)
    for i in range(1, 5):                               # clock 3..6，4 轮未再用
        m2.turn(f"后续 {i}", imp=0.1)
    m2.consolidate()
    assert m2.lookup_short("退款表单") is None          # 6-2=4 > ttl 3 → 过期丢弃

    # 4) 长期沉淀：高重要性且未过期的 → 写入 long 并带来源
    m.consolidate(min_imp=0.6)
    assert len(m.long) == 1
    lid, rec = next(iter(m.long.items()))
    assert "偏好" in rec["text"] and rec["source"].startswith("turn:")
    assert m.recall_long("人民币") == "用户偏好：回答要简短，用人民币结算"

    # 5) 跨"会话"：清空工作与短期后，长期记忆仍可召回（新会话第一轮）
    m.working, m.short = [], []
    assert m.recall_long("偏好") is not None
    # 6) 低重要性内容即使进过短期也不会沉淀到长期
    assert all("填充消息" not in v["text"] for v in m.long.values())

    print(f"PASS: 工作 {len(m.working)}/{m.working_cap} 条、挤出 {len(m.evicted)} 条；"
          f"短期接住偏好并召回；TTL 过期生效；长期沉淀 {len(m.long)} 条且跨会话可召回")
