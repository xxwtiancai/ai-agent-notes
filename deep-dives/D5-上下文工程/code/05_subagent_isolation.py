"""
D5 / 06-子Agent与上下文隔离 — 隔离 vs 共享的 token 与效果对比
验证：子Agent把 4000 token 的过程留在自己的上下文里、只回 150 token 结论，主上下文
不随子任务膨胀；代价是"brief 写不清就会丢关键约束"，所以隔离与充分的任务简报必须同时成立
（06-子Agent与上下文隔离/01、02、04；02-只回收结论不回收过程）。
跑法：python deep-dives/D5-上下文工程/code/05_subagent_isolation.py
依赖：仅 Python 标准库
"""
PARENT_BASE = 2000        # 主 Agent 初始上下文 token
SUB_PROCESS = 4000        # 子Agent 过程 token（工具返回 + 中间推理）
SUB_CONCLUSION = 150      # 只回收结论的 token
BRIEF_GOOD = 120          # 合格简报：任务 + 约束 + 验收标准
BRIEF_BAD = 20            # 敷衍简报：只给一句话
MIN_BRIEF = 80


def parent_quality(ctx_tokens):
    """主上下文越长、越容易被无关过程干扰：超过 3000 tok 后每 1000 tok 掉 2 个点。"""
    return max(0.55, 0.95 - 0.02 * max(0, ctx_tokens - 3000) / 1000)


def run(mode, n_subs=4, brief_tokens=BRIEF_GOOD):
    parent_ctx, total_input = PARENT_BASE, 0
    quality, trace = [], []
    for i in range(n_subs):
        sub_in = brief_tokens + 800                 # 子Agent：简报 + 子任务工具定义
        total_input += sub_in + SUB_PROCESS         # 子Agent 内部消耗
        if mode == "shared":
            parent_ctx += SUB_PROCESS
        else:
            parent_ctx += SUB_CONCLUSION
        total_input += parent_ctx                   # 主 Agent 整合一步，重发整段上下文
        sub_ok = brief_tokens >= MIN_BRIEF          # 简报不足 → 子Agent 会漏约束
        q = parent_quality(parent_ctx) * (1.0 if sub_ok else 0.75)
        quality.append(q)
        trace.append(parent_ctx)
    return {"input_tokens": total_input, "cost_usd": total_input * 3 / 1e6,
            "avg_quality": sum(quality) / n_subs, "parent_ctx_trace": trace}


if __name__ == "__main__":
    shared = run("shared")
    isolated = run("isolated")

    # 1) token：共享模式下主上下文线性膨胀到 18000，隔离模式稳定在 2000-2600
    assert shared["parent_ctx_trace"] == [6000, 10000, 14000, 18000]
    assert isolated["parent_ctx_trace"] == [2150, 2300, 2450, 2600]
    assert isolated["input_tokens"] < shared["input_tokens"] * 0.5
    assert isolated["cost_usd"] < shared["cost_usd"] * 0.5

    # 2) 效果：主上下文被过程塞满后，隔离模式的任务质量更高（且差距逐步拉大）
    assert isolated["avg_quality"] > shared["avg_quality"] + 0.10

    # 3) 隔离的代价：简报敷衍 → 子Agent 拿不到约束，质量明显下滑
    bad_brief = run("isolated", brief_tokens=BRIEF_BAD)
    assert bad_brief["avg_quality"] < isolated["avg_quality"] - 0.15
    assert bad_brief["input_tokens"] < isolated["input_tokens"]   # 省了 token 却丢了质量
    # 补足简报后恢复（简报成本 100 token 远小于返工成本）
    fixed = run("isolated", brief_tokens=BRIEF_GOOD)
    assert fixed["avg_quality"] == isolated["avg_quality"]

    # 4) 隔离不是"越早越好"：任务不需要下钻时（1 个子任务、简单），共享也够用
    one_shared = run("shared", n_subs=1)
    one_iso = run("isolated", n_subs=1)
    assert one_shared["avg_quality"] > 0.85
    assert one_iso["input_tokens"] < one_shared["input_tokens"]   # 哪怕 1 次，隔离开销也更低

    print(f"PASS: 共享 {shared['input_tokens']} tok / 质量 {shared['avg_quality']:.2f}；"
          f"隔离 {isolated['input_tokens']} tok / 质量 {isolated['avg_quality']:.2f}；"
          f"敷衍简报质量 {bad_brief['avg_quality']:.2f}（省 {isolated['input_tokens'] - bad_brief['input_tokens']} tok 但掉分）")
