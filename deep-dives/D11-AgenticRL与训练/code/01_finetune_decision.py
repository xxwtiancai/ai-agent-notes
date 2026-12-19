"""
D11 / 01-为什么微调Agent — 微调 / 提示工程 / RAG 的决策检查表（可执行的判据）
验证：微调不是第一选择。按"有没有评测 → 错在哪类 → 提示试过没 → 数据够不够"的顺序做判定，
结论可以落成确定性分支而不是感觉；错误类型决定手段，数据量/预算不足则回退（01/01、02、03、05）。
跑法：python deep-dives/D11-AgenticRL与训练/code/01_finetune_decision.py
依赖：仅 Python 标准库
"""


def decide(c):
    """c: {eval_ready, error_type, prompt_tried, n_examples, budget_usd, has_rl_team}"""
    if not c.get("eval_ready"):
        return {"recommend": "build_eval_first", "next": "先建 50-200 条评测集并记录基线分数",
                "reasons": ["没有评测就无法证明微调有效，这是所有方案的前置条件"]}
    et = c.get("error_type")
    if et == "knowledge_gap":
        return {"recommend": "rag", "next": "接检索 + 引用校验；知识更新频繁时不要往权重里塞",
                "reasons": ["知识缺失/时效问题：RAG 可控、可更新、可溯源，微调记知识还易过时"]}
    if et == "reasoning":
        return {"recommend": "not_sft", "next": "先试提示/流程分解/工具；要训则走过程奖励或 RL 另立项",
                "reasons": ["多步推理/规划不是 SFT 的强项，前置条件不满足时投入产出比很低"]}
    if et in ("format", "style", "tool_protocol"):
        if not c.get("prompt_tried"):
            return {"recommend": "prompt", "next": "先上强约束提示/结构化输出/约束解码并测一轮",
                    "reasons": ["格式类问题先试提示，成本最低且可回滚"]}
        if c.get("n_examples", 0) < 300:
            return {"recommend": "not_yet", "next": f"样本 {c.get('n_examples', 0)} 条 < 300：先补数据",
                    "reasons": ["小样本微调容易过拟合并伤及通用能力，数据不够不启动"]}
        if c.get("budget_usd", 0) < 50:
            return {"recommend": "not_yet", "next": "预算不足：先攒评测与数据，或换更强基座",
                    "reasons": ["微调有训练+评测+回归成本，预算 < $50 连一次可信对比都做不完"]}
        return {"recommend": "finetune", "next": "建训练/验证/留出集，训后同一评测集对比 + 退化检测",
                "reasons": ["提示已试无效、错误是格式/协议类、样本与预算充足 → 微调是合适的杠杆"]}
    return {"recommend": "manual_review", "next": "错误类型未分类：先做错误分析再选手段",
            "reasons": ["说不清错在哪类时，任何手段都可能打空"]}


CASES = [
    ("知识库过时导致答非所问", {"eval_ready": True, "error_type": "knowledge_gap"}, "rag"),
    ("评测集还没建", {"eval_ready": False, "error_type": "format"}, "build_eval_first"),
    ("输出 JSON 字段总错，还没试提示", {"eval_ready": True, "error_type": "format", "prompt_tried": False}, "prompt"),
    ("提示试过仍错格式，仅 120 条样本", {"eval_ready": True, "error_type": "format", "prompt_tried": True,
                                       "n_examples": 120, "budget_usd": 500}, "not_yet"),
    ("提示试过仍错协议，800 条样本，预算充足", {"eval_ready": True, "error_type": "tool_protocol", "prompt_tried": True,
                                             "n_examples": 800, "budget_usd": 300}, "finetune"),
    ("多步规划总跑偏", {"eval_ready": True, "error_type": "reasoning", "prompt_tried": True, "n_examples": 2000,
                       "budget_usd": 2000}, "not_sft"),
    ("样本够但没钱", {"eval_ready": True, "error_type": "style", "prompt_tried": True, "n_examples": 900,
                    "budget_usd": 20}, "not_yet"),
    ("还没做过错误分类", {"eval_ready": True, "error_type": "unknown"}, "manual_review"),
]

if __name__ == "__main__":
    results = []
    for name, facts, want in CASES:
        r = decide(facts)
        results.append((name, r["recommend"]))
        assert r["recommend"] == want, (name, r)
        assert len(r["reasons"]) >= 1 and r["next"]

    # 1) 顺序不变式：没有评测 → 永远先建评测（哪怕其它条件完美）
    perfect = {"eval_ready": True, "error_type": "format", "prompt_tried": True,
               "n_examples": 5000, "budget_usd": 10_000}
    assert decide(perfect)["recommend"] == "finetune"
    assert decide(dict(perfect, eval_ready=False))["recommend"] == "build_eval_first"

    # 2) 同一错误类型，数据/提示条件变化 → 结论单调推进: prompt → not_yet → finetune
    seq = [decide({"eval_ready": True, "error_type": "style", "prompt_tried": False})["recommend"],
           decide({"eval_ready": True, "error_type": "style", "prompt_tried": True, "n_examples": 100})["recommend"],
           decide({"eval_ready": True, "error_type": "style", "prompt_tried": True, "n_examples": 600, "budget_usd": 200})["recommend"]]
    assert seq == ["prompt", "not_yet", "finetune"], seq

    # 3) 知识类错误任何条件下都不落到 finetune（避免"往权重里塞知识"）
    for n in (100, 1000, 10000):
        assert decide({"eval_ready": True, "error_type": "knowledge_gap", "prompt_tried": True,
                       "n_examples": n, "budget_usd": 9999})["recommend"] == "rag"

    # 4) 判定必须给出下一步与理由（可执行、可复核）
    for name, facts, _ in CASES:
        r = decide(facts)
        assert r["next"] and r["reasons"][0]
    print("PASS: 8 个决策用例全部命中；不变式（先评测 / 知识不进权重 / 条件单调）成立")
    print("  分布:", {k: sum(1 for _, v in results if v == k) for k in sorted({v for _, v in results})})
