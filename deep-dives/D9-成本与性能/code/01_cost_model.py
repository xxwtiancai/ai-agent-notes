"""
D9 / 01-成本模型 — 一次任务的 token / 延迟 / 成本构成拆解
验证：Agent 成本 = 多轮 prompt 重发 + 缓存折扣 + 输出 + 工具费；ReAct 循环的成本倍数
主要来自"上下文反复重发"而非输出，因此拆解必须按环节记账（01-成本模型/02、04、05）。
跑法：python deep-dives/D9-成本与性能/code/01_cost_model.py
依赖：仅 Python 标准库
"""

# 示例单价（USD / 1M tokens，量级取 2026-12 公开价位），cached_in 为命中缓存的输入折扣价
PRICE = {"big": {"in": 3.0, "cached_in": 0.3, "out": 15.0},
         "small": {"in": 0.15, "cached_in": 0.015, "out": 0.6}}


def llm_cost(model, prompt_tokens, cached_tokens, completion_tokens):
    """cached_tokens 是 prompt_tokens 的子集，按折扣价计。"""
    p = PRICE[model]
    assert 0 <= cached_tokens <= prompt_tokens
    return ((prompt_tokens - cached_tokens) * p["in"] + cached_tokens * p["cached_in"]
            + completion_tokens * p["out"]) / 1_000_000


def summarize(steps, success=True):
    total = 0.0
    by = {"prompt": 0.0, "cached_prompt": 0.0, "completion": 0.0, "tool": 0.0}
    tokens = {"in": 0, "cached": 0, "out": 0}
    wall_ms = 0
    for s in steps:
        wall_ms += s["latency_ms"]
        if s["kind"] == "llm":
            p = PRICE[s["model"]]
            prompt = (s["in"] - s["cached"]) * p["in"] / 1e6
            cached = s["cached"] * p["cached_in"] / 1e6
            comp = s["out"] * p["out"] / 1e6
            c = prompt + cached + comp
            by["prompt"] += prompt
            by["cached_prompt"] += cached
            by["completion"] += comp
            tokens["in"] += s["in"]
            tokens["cached"] += s["cached"]
            tokens["out"] += s["out"]
        else:
            c = s["cost"]
            by["tool"] += c
        total += c
    assert abs(total - sum(by.values())) < 1e-12   # 分项之和必须等于总额
    return {"total": total, "by": by, "tokens": tokens, "wall_ms": wall_ms,
            "cost_per_success": total / 1 if success else None}


TASK_SINGLE = [
    {"kind": "llm", "model": "big", "in": 1200, "cached": 0, "out": 200, "latency_ms": 2100},
    {"kind": "llm", "model": "big", "in": 1400, "cached": 1200, "out": 600, "latency_ms": 4200},
]
TASK_LOOP = [  # 6 步 ReAct：每步把历史重新发一遍（标记 cached 模拟缓存命中）
    {"kind": "llm", "model": "big", "in": 1200 + k * 1100, "cached": 1200 + max(0, (k - 1)) * 1100,
     "out": 180, "latency_ms": 1800 + k * 100}
    for k in range(6)
] + [
    {"kind": "tool", "name": "search", "cost": 0.002, "latency_ms": 800},
    {"kind": "tool", "name": "fetch", "cost": 0.0, "latency_ms": 500},
]

if __name__ == "__main__":
    # 1) 手算校验：big 模型 1200 in / 0 cached / 200 out = (3600 + 3000)/1e6
    assert abs(llm_cost("big", 1200, 0, 200) - 0.0066) < 1e-9
    # 命中缓存：1200 中 1000 走缓存折扣，只贵 0.3/1M
    assert llm_cost("big", 1200, 1000, 0) < llm_cost("big", 1200, 0, 0)
    assert abs(llm_cost("big", 1200, 1200, 0) - 1200 * 0.3 / 1e6) < 1e-12

    single = summarize(TASK_SINGLE)
    loop = summarize(TASK_LOOP)
    # 2) 拆解：循环模式下 prompt 重发是成本大头（>50%）
    prompt_share = (loop["by"]["prompt"] + loop["by"]["cached_prompt"]) / loop["total"]
    assert prompt_share > 0.5, loop["by"]
    assert loop["tokens"]["in"] > 4 * single["tokens"]["in"]   # 输入 token 被放大 4 倍以上

    # 3) ReAct 成本倍数：同一任务循环模式总成本 > 单次 2 倍
    mult = loop["total"] / single["total"]
    assert mult > 2.0, mult
    # 去掉缓存折扣的对照：没有 prompt cache 时循环成本更高
    no_cache = summarize([dict(s, cached=0) for s in TASK_LOOP if s["kind"] == "llm"]
                        + [s for s in TASK_LOOP if s["kind"] != "llm"])
    assert no_cache["total"] > loop["total"]
    saved = 1 - loop["total"] / no_cache["total"]
    assert saved > 0.15

    # 4) 延迟构成：模型的串行等待占绝对多数
    llm_ms = sum(s["latency_ms"] for s in TASK_LOOP if s["kind"] == "llm")
    assert llm_ms / loop["wall_ms"] > 0.7
    # 工具费虽小但不可忽略：单次 search 0.002 × 100 次调用就追平一次大模型调用
    assert abs(0.002 * 100 - 0.2) < 1e-12 and 0.002 * 100 > single["total"]

    # 5) 每成功任务成本：失败不产生成功，口径必须报 None 而不是 0
    assert summarize(TASK_LOOP, success=False)["cost_per_success"] is None
    assert summarize(TASK_LOOP, success=True)["cost_per_success"] == loop["total"]

    print(f"PASS: 单次 ${single['total']:.4f} → 循环 ${loop['total']:.4f}（{mult:.1f}×）；"
          f"prompt 占比 {prompt_share:.0%}；缓存省 {saved:.0%}；延迟 {loop['wall_ms']}ms")
