"""
D10 / 03-深度研究Agent — 搜索规划 + 来源评估 + 带引用报告
验证：研究报告的每个数字都必须有可追溯来源，且来源要过"可信度 + 多源印证"两道筛：
低质/过时来源被剔除、孤证冲突要显式标注而不能悄悄选一个；检索在该停的时候停（03/01、02、05、06）。
跑法：python deep-dives/D10-垂直Agent深潜/code/03_deep_research.py
依赖：仅 Python 标准库
"""
import re

# 演示语料（合成数据，用于验证方法而非事实陈述）
CORPUS = [
    {"id": "d1", "domain": "stats.gov.cn", "date": "2026-11", "text": "2026 年某行业市场规模 1200 亿元，同比增长 12%。",
     "claims": {"市场规模": "1200 亿元", "同比增速": "12%"}},
    {"id": "d2", "domain": "research.org", "date": "2026-10", "text": "行业规模约 1200 亿元，增速 12%。",
     "claims": {"市场规模": "1200 亿元", "同比增速": "12%"}},
    {"id": "d3", "domain": "blog.example", "date": "2024-03", "text": "2024 年规模 900 亿元，增速 8%。",
     "claims": {"市场规模": "900 亿元", "同比增速": "8%"}},
    {"id": "d4", "domain": "news.example", "date": "2026-12", "text": "最新报告称增速达 18%，市场规模 1300 亿元。",
     "claims": {"市场规模": "1300 亿元", "同比增速": "18%"}},
    {"id": "d5", "domain": "partner.example", "date": "2026-12", "text": "头部厂商份额：A 35%，B 22%。",
     "claims": {"厂商份额": "A 35% / B 22%"}},
    {"id": "d6", "domain": "forum.example", "date": "2025-01", "text": "传闻市场规模 5000 亿元。",
     "claims": {"市场规模": "5000 亿元"}},
]
TIER = {"stats.gov.cn": 3.0, "research.org": 2.5, "news.example": 2.0, "partner.example": 1.5,
        "blog.example": 0.8, "forum.example": 0.2}
MIN_CRED = 2.5
QUERIES = [("市场规模", 1), ("同比增速", 2), ("厂商份额", 3), ("市场规模 最新", 4)]   # (query, round)


def credibility(doc):
    fresh = 2.0 if doc["date"].startswith("2026") else (1.0 if doc["date"].startswith("2025") else 0.5)
    return TIER[doc["domain"]] + fresh


def search(query):
    q = query.replace(" 最新", "")
    return [d for d in CORPUS if q in d["text"]]


def research(max_rounds=4):
    accepted = [d for d in CORPUS if credibility(d) >= MIN_CRED]
    rejected = [d for d in CORPUS if credibility(d) < MIN_CRED]
    by_id = {d["id"]: d for d in accepted}
    evidence = {}        # claim -> {value -> [doc_id...]}
    seen_pairs, rounds, stop_reason, trace = set(), 0, "max_rounds", []
    for query, rnd in QUERIES[:max_rounds]:
        rounds = rnd
        new_pairs = 0
        q = query.replace(" 最新", "")
        for d in accepted:
            if q not in d["claims"]:
                continue
            claim, val = q, d["claims"][q]
            if (claim, val) not in seen_pairs:
                seen_pairs.add((claim, val))
                new_pairs += 1
            evidence.setdefault(claim, {}).setdefault(val, [])
            if d["id"] not in evidence[claim][val]:
                evidence[claim][val].append(d["id"])
        trace.append((query, new_pairs))
        if new_pairs == 0:                       # 这一轮没带来新事实 → 停
            stop_reason = "no_new_facts"
            break
    # 结论解析：按"来源可信度之和"选主值；其余非空值记为冲突（不静默丢弃）
    resolved = {}
    for claim, vals in evidence.items():
        scored = [(sum(credibility(by_id[i]) for i in ids), val, ids) for val, ids in vals.items()]
        scored.sort(key=lambda x: (-x[0], x[1]))
        best = scored[0]
        resolved[claim] = {"value": best[1], "citations": sorted(best[2]),
                           "conflicts": [{"value": v, "citations": sorted(ids)} for _, v, ids in scored[1:]]}
    return {"resolved": resolved, "rejected": [d["id"] for d in rejected], "rounds": rounds,
            "stop_reason": stop_reason, "trace": trace}


def render(result):
    lines = ["# 行业研究简报（合成示例）", ""]
    for claim, r in result["resolved"].items():
        cites = "".join(f"[{c}]" for c in r["citations"])
        lines.append(f"- {claim}：{r['value']} {cites}")
        for c in r["conflicts"]:
            cc = "".join(f"[{x}]" for x in c["citations"])
            lines.append(f"  - 冲突：另有来源称 {c['value']} {cc}（未获多源印证，未采纳）")
    return "\n".join(lines)


if __name__ == "__main__":
    res = research()
    rep = render(res)

    # 1) 来源筛选：论坛/旧博客被剔除，报告里不出现它们的数字
    assert set(res["rejected"]) == {"d3", "d6"}
    assert "5000" not in rep and "900 亿元" not in rep

    # 2) 多源印证的主结论：1200 亿元与 12% 各由两个可信来源支撑
    assert res["resolved"]["市场规模"]["value"] == "1200 亿元"
    assert res["resolved"]["市场规模"]["citations"] == ["d1", "d2"]
    assert res["resolved"]["同比增速"]["citations"] == ["d1", "d2"]
    assert res["resolved"]["厂商份额"]["citations"] == ["d5"]

    # 3) 孤证冲突显式标注：d4（新但孤证）的 18%/1300 只作为冲突出现，不被写成主值
    g = res["resolved"]["同比增速"]
    assert g["value"] == "12%"
    assert {"value": "18%", "citations": ["d4"]} in g["conflicts"]
    assert "冲突" in rep and "18%" in rep and "未采纳" in rep

    # 4) 引用完整性：报告里每个带数字的结论行都有 [d..] 引用；无引用结论为 0 条
    claim_lines = [l for l in rep.splitlines() if l.startswith("- ")]
    assert len(claim_lines) == 3 and all(re.search(r"\[d\d+\]", l) for l in claim_lines)
    cited = set(re.findall(r"\[(d\d+)\]", rep))
    assert cited <= {d["id"] for d in CORPUS if credibility(d) >= MIN_CRED}
    assert "d4" in cited                    # 冲突来源同样标出，读者可自行核查

    # 5) 停止条件：第 4 轮"最新"查询没有带来新事实 → 停止而不是无限搜
    assert res["stop_reason"] == "no_new_facts" and res["rounds"] == 4
    assert res["trace"] == [("市场规模", 2), ("同比增速", 2), ("厂商份额", 1), ("市场规模 最新", 0)]

    print(f"PASS: {len(res['resolved'])} 条结论全部带引用；剔除 {res['rejected']}；"
          f"冲突标注 {len(g['conflicts'])} 条；{res['rounds']} 轮后因 no_new_facts 停止")
