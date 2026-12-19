"""
D9 / 03-缓存与复用 — 语义缓存 + 失效处理
验证：语义缓存能命中改写过的重复提问，但"余弦相似 ≠ 同一问题"——差一个订单号就能误命中；
因此必须加实体/槽位一致性校验 + 文档版本失效，否则省的钱会用错误答案还回去（03-缓存与复用/02、04）。
跑法：python deep-dives/D9-成本与性能/code/04_semantic_cache.py
依赖：仅 Python 标准库
"""
import hashlib
import math
import re

DIM = 64
THRESHOLD = 0.80


def embed(text):
    """字符二元组哈希到固定维向量（真实系统用 embedding 模型，这里只需要可比的相似度）。"""
    t = re.sub(r"\s+", "", text.lower())
    v = [0.0] * DIM
    for i in range(len(t) - 1):
        h = int(hashlib.md5(t[i:i + 2].encode()).hexdigest(), 16)
        v[h % DIM] += 1.0
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))


def entities(text):
    """槽位：订单号/金额等可变实体。语义缓存必须对齐它们。"""
    return frozenset(re.findall(r"[A-Z]\d{4,}", text.upper()))


class SemanticCache:
    def __init__(self, guard_entities=True):
        self.guard = guard_entities
        self.items = []   # (vec, text, answer, doc_version, ents)
        self.stats = {"hit": 0, "miss": 0, "stale": 0, "slot_reject": 0}

    def get(self, query, doc_version, current_version):
        qv, qe = embed(query), entities(query)
        best, best_sim = None, 0.0
        for it in self.items:
            s = cosine(qv, it[0])
            if s > best_sim:
                best, best_sim = it, s
        if best is None or best_sim < THRESHOLD:
            self.stats["miss"] += 1
            return None, best_sim, "no_confident_match"
        if best[3] != current_version:      # 文档版本已变 → 缓存失效
            self.stats["stale"] += 1
            return None, best_sim, "stale_doc_version"
        if self.guard and qe != best[4]:    # 实体不一致 → 近似但不同的问题
            self.stats["slot_reject"] += 1
            return None, best_sim, "entity_mismatch"
        self.stats["hit"] += 1
        return best[2], best_sim, "hit"

    def put(self, query, answer, doc_version):
        self.items.append((embed(query), query, answer, doc_version, entities(query)))


if __name__ == "__main__":
    q1 = "查一下订单 A1001 的物流状态"
    paraphrase = "帮我查订单 A1001 的物流状态"
    other_order = "查一下订单 A1002 的物流状态"     # 只差一个数字
    unrelated = "怎么开发票"

    c = SemanticCache(guard_entities=True)
    c.put(q1, "A1001 已签收", doc_version=3)

    ans, sim, why = c.get(paraphrase, 3, 3)
    assert ans == "A1001 已签收" and why == "hit" and sim >= THRESHOLD

    # 危险案例：另一个订单，相似度同样很高
    vecs = (embed(q1), embed(paraphrase), embed(other_order), embed(unrelated))
    sim_other = cosine(vecs[0], vecs[2])
    assert sim_other >= THRESHOLD, sim_other      # 纯向量看到它"很像"
    assert entities(q1) != entities(other_order)

    # 1) 有槽位校验：拒绝误命中，而不是回错答案
    ans2, sim2, why2 = c.get(other_order, 3, 3)
    assert ans2 is None and why2 == "entity_mismatch" and sim2 >= THRESHOLD

    # 2) 无槽位校验的对照：同一个缓存会错误命中，把 A1001 的答案给 A1002
    naive = SemanticCache(guard_entities=False)
    naive.put(q1, "A1001 已签收", doc_version=3)
    ans3, _, why3 = naive.get(other_order, 3, 3)
    assert ans3 == "A1001 已签收" and why3 == "hit"   # 这就是语义缓存的真实风险

    # 3) 不相关的问题：低相似度直接 miss
    ans4, sim4, why4 = c.get(unrelated, 3, 3)
    assert ans4 is None and sim4 < THRESHOLD and why4 == "no_confident_match"

    # 4) 失效：文档版本从 3 升到 4 → 旧缓存命中即判 stale
    c.put(paraphrase, "A1001 已签收", doc_version=3)
    ans5, _, why5 = c.get("查一下订单 A1001 的物流状态", doc_version=3, current_version=4)
    assert ans5 is None and why5 == "stale_doc_version"

    assert c.stats["hit"] >= 1 and c.stats["slot_reject"] >= 1 and c.stats["stale"] >= 1
    print(f"PASS: 改写命中 sim={sim:.2f}；跨订单 sim={sim_other:.2f} 被槽位拒绝（裸缓存会误命中）；"
          f"版本变更即失效；stats={c.stats}")
