"""
D1 / 04-治理与纠错 — 溯源 / 过期 / 纠错 / 用户可见
验证：记忆要能被治理：每条可溯源到来源、到期进入复核、被用户纠正时留旧版本可追溯、
用户看得到也能删得掉（被遗忘权），且"记错了"能由新事实冲突触发复核（04/01、02、03、04）。
跑法：python deep-dives/D1-记忆系统/code/04_governance.py
依赖：仅 Python 标准库
"""
import copy


class MemoryGov:
    def __init__(self, review_days=90):
        self.review_days = review_days
        self.recs = {}
        self.audit = []
        self._seq = 0

    def add(self, text, source, created, kind="preference"):
        self._seq += 1
        mid = f"M{self._seq}"
        self.recs[mid] = {"id": mid, "text": text, "source": dict(source), "created": created,
                          "review_at": created + self.review_days, "kind": kind, "rev": 1,
                          "history": [], "status": "active"}
        self.audit.append(("add", mid, created, "system"))
        return mid

    def provenance(self, mid):
        r = self.recs[mid]
        return {"id": mid, "source": r["source"], "rev": r["rev"],
                "history": copy.deepcopy(r["history"]), "status": r["status"]}

    def due_for_review(self, now):
        return [m for m, r in self.recs.items()
                if r["status"] == "active" and now >= r["review_at"]]

    def review(self, mid, now, keep=True):
        r = self.recs[mid]
        if not keep:
            r["status"] = "expired"
            self.audit.append(("expire", mid, now, "review"))
        else:
            r["review_at"] = now + self.review_days
            self.audit.append(("refresh", mid, now, "review"))

    def correct(self, mid, new_text, by, now, reason):
        r = self.recs[mid]
        r["history"].append({"rev": r["rev"], "text": r["text"], "source": r["source"]})
        r["text"], r["rev"], r["status"] = new_text, r["rev"] + 1, "active"
        r["source"] = {"by": by, "ts": now, "reason": reason}
        self.audit.append(("correct", mid, now, by, reason))
        return r["rev"]

    def flag_conflict(self, new_fact, now):
        """新事实与旧记忆冲突 → 标记待复核，而不是悄悄并存。"""
        hits = [m for m, r in self.recs.items()
                if r["status"] == "active" and r["text"].split("：")[0] == new_fact.split("：")[0]
                and r["text"] != new_fact]
        for m in hits:
            self.recs[m]["status"] = "needs_review"
            self.audit.append(("conflict_flag", m, now, "system"))
        return hits

    def forget(self, mid, by, now):
        self.recs[mid]["status"] = "deleted"
        self.recs[mid]["text"] = "[已删除]"
        self.audit.append(("forget", mid, now, by))

    def recall(self, kw):
        return [r["text"] for r in self.recs.values()
                if r["status"] == "active" and kw in r["text"]]

    def user_view(self):
        """用户可见：只展示未删除的条目：内容、来源简述、版本、状态。"""
        return [{"id": m, "text": r["text"], "why": f"来自{r['source'].get('by', '对话')}@{r['source'].get('ts', r['created'])}",
                 "rev": r["rev"], "status": r["status"]}
                for m, r in self.recs.items() if r["status"] != "deleted"]


if __name__ == "__main__":
    g = MemoryGov(review_days=90)
    m1 = g.add("饮品偏好：喜欢美式咖啡", {"turn": 12, "ts": 10}, created=10)
    m2 = g.add("结算币种：人民币", {"turn": 20, "ts": 30}, created=30)

    # 1) 溯源：每条记忆都能回答"哪来的、第几版、改过什么"
    pv = g.provenance(m1)
    assert pv["source"] == {"turn": 12, "ts": 10} and pv["rev"] == 1 and pv["history"] == []
    assert all(r["source"] for r in g.recs.values())

    # 2) 过期：100 天时 m1 到期（created 10 + 90），m2 还没到（30+90=120）
    assert g.due_for_review(now=100) == [m1]
    g.review(m1, now=100, keep=True)
    assert g.due_for_review(now=110) == [] and g.recs[m1]["review_at"] == 190
    # 复核后仍过期规则不变：到 190 再次进复核；这次选择过期 → 不再被召回
    assert g.due_for_review(now=190) == [m1, m2]
    g.review(m1, now=190, keep=False)
    assert g.recall("美式") == [] and g.recall("人民币") == ["结算币种：人民币"]

    # 3) 纠错：用户说记错了 → 新值生效、旧值进历史、版本号 +1、审计留痕
    rev = g.correct(m2, "结算币种：港币", by="user", now=50, reason="用户纠正：记错了")
    assert rev == 2 and g.recall("币种") == ["结算币种：港币"]
    pv2 = g.provenance(m2)
    assert pv2["history"][0]["text"] == "结算币种：人民币" and pv2["history"][0]["rev"] == 1
    assert g.audit[-1] == ("correct", m2, 50, "user", "用户纠正：记错了")

    # 4) 记错了的另一种发现方式：新事实冲突 → 自动标 needs_review，不静默并存
    m3 = g.add("饮品偏好：喜欢拿铁", {"turn": 33, "ts": 60}, created=60)
    flagged = g.flag_conflict("饮品偏好：喜欢美式咖啡", now=70)
    assert m3 in flagged and g.recs[m3]["status"] == "needs_review"
    assert g.recall("拿铁") == []                    # 待复核期间不注入，防止两套偏好打架

    # 5) 用户可见 + 可删除：列表里能看懂每条记忆与来源；删除后不可召回也不可见
    view = g.user_view()
    assert any(v["id"] == m2 and "港币" in v["text"] and "rev" in v for v in view)
    assert any(v["id"] == m3 and v["status"] == "needs_review" for v in view)
    g.forget(m2, by="user", now=80)
    assert g.recall("币种") == [] and all(v["id"] != m2 for v in g.user_view())
    assert g.provenance(m2)["status"] == "deleted"
    assert ("forget", m2, 80, "user") in g.audit

    # 6) 审计完整：add / refresh / expire / correct / conflict_flag / forget 全部留痕且带操作人
    kinds = {a[0] for a in g.audit}
    assert {"add", "refresh", "expire", "correct", "conflict_flag", "forget"} <= kinds
    assert all(len(a) >= 4 for a in g.audit)
    print(f"PASS: 6 类治理动作全部留痕（{len(g.audit)} 条审计）；复核/纠正/冲突/删除均生效，"
          f"用户视图 {len(g.user_view())} 条")
