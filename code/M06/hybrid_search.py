"""
M06 / 04 — 混合检索（BM25 + 向量）+ Rerank 最小实现
验证：纯向量对「精确术语」会漏；混合检索两路互补；Rerank 只对少量候选做
跑法：python code/M06/hybrid_search.py
依赖：标准库
"""
from __future__ import annotations
import math
from collections import Counter

DOCS = [
    "年假申请需提前 3 天提交，年假 5 天",
    "病假需要医疗证明，病假 10 天",
    "报销需提交发票与审批单",
    "型号 XJ-2024-07 的报销标准为 80%",
]


# ---------- ① BM25（关键词） ----------
def bm25(query: str, docs: list[str]) -> list[float]:
    q = [w for w in set(query) if w.strip()]
    N = len(docs)
    avgdl = sum(len(d) for d in docs) / N
    scores = []
    for d in docs:
        tf = sum(d.count(w) for w in q)          # 简化：词频之和
        dl = len(d)
        scores.append(tf * (2.2 + 1) / (tf + 2.2 * (1 - 0.75 + 0.75 * dl / avgdl)) if tf else 0.0)
    return scores


# ---------- ② 向量（语义近似：字符 bigram 重叠） ----------
def vector(query: str, docs: list[str]) -> list[float]:
    def grams(s): return {s[i:i + 2] for i in range(len(s) - 1)}
    qg = grams(query)
    out = []
    for d in docs:
        dg = grams(d)
        out.append(len(qg & dg) / max(1, len(qg | dg)))
    return out


# ---------- ③ RRF 融合 ----------
def rrf(a: list[float], b: list[float], k: int = 60) -> list[float]:
    def rank(scores):
        order = sorted(range(len(scores)), key=lambda i: -scores[i])
        return {i: r + 1 for r, i in enumerate(order)}
    ra, rb = rank(a), rank(b)
    return [1 / (k + ra[i]) + 1 / (k + rb[i]) for i in range(len(a))]


# ---------- ④ Rerank（Cross-Encoder 的简化：查询短语/词共现 + 标题命中） ----------
def rerank(query: str, candidates: list[str], top_k: int = 2) -> list[str]:
    def cross_score(d: str) -> float:
        return sum(1 for w in set(query) if w in d) / max(1, len(set(query)))
    return sorted(candidates, key=lambda d: -cross_score(d))[:top_k]


def search(query: str, use_hybrid: bool = True, top_k: int = 2):
    if use_hybrid:
        scores = rrf(bm25(query, DOCS), vector(query, DOCS))
    else:
        scores = vector(query, DOCS)
    order = sorted(range(len(DOCS)), key=lambda i: -scores[i])
    cands = [DOCS[i] for i in order[:6]]          # 只对少量候选做 Rerank
    return rerank(query, cands, top_k=top_k)


if __name__ == "__main__":
    q_term = "XJ-2024-07 报销"           # 精确术语类查询
    q_oral = "年假怎么申请"               # 口语类查询

    print("== 精确术语查询:", q_term)
    print("  纯向量 top2 →", search(q_term, use_hybrid=False))
    print("  混合   top2 →", search(q_term, use_hybrid=True))
    assert any("XJ-2024-07" in d for d in search(q_term, use_hybrid=True)), "混合检索应命中型号"

    print("== 口语查询:", q_oral)
    print("  纯向量 top2 →", search(q_oral, use_hybrid=False))
    print("  混合   top2 →", search(q_oral, use_hybrid=True))
    assert any("年假" in d for d in search(q_oral, use_hybrid=True))

    print("\n结论：精确术语靠 BM25，口语靠向量 —— 混合检索两路互补；Rerank 只对 top-6 候选做")
