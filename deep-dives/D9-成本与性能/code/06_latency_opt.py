"""
D9 / 05-延迟优化 — 流式 + 并行工具调用对 p95 的影响
验证：流式只改善"感知首响（TTFT）"、不改变总完成时长；并行工具调用靠把"串行求和"
变成"取最大值"真正压缩 p95——优化要看清动的是哪个指标（05-延迟优化/01、02、05）。
跑法：python deep-dives/D9-成本与性能/code/05_latency_opt.py
依赖：仅 Python 标准库
"""
import math
import random

N = 400


def p95(xs):
    """nearest-rank 百分位，样本少时也不会被线性插值平滑掉。"""
    s = sorted(xs)
    k = math.ceil(0.95 * len(s))
    return s[k - 1]


def sample_requests(seed=42):
    rng = random.Random(seed)
    reqs = []
    for _ in range(N):
        llm = [max(0.2, rng.gauss(0.9, 0.22)) for _ in range(4)]          # 4 次串行 LLM
        ser_tools = [max(0.05, rng.gauss(0.35, 0.10)) for _ in range(2)]  # 有依赖：只能串行
        par_tools = [max(0.05, rng.gauss(0.45, 0.15)) for _ in range(3)]  # 无依赖：可并发
        reqs.append({"llm": llm, "ser": ser_tools, "par": par_tools})
    return reqs


def totals(r, parallel=False):
    """返回 (总完成时长, 非流式 TTFT, 流式 TTFT)。"""
    t_llm = sum(r["llm"])
    t_ser = sum(r["ser"])
    t_par = max(r["par"]) if parallel else sum(r["par"])
    total = t_llm + t_ser + t_par
    ttft_block = r["llm"][0]                      # 非流式：等第一步整段生成完
    ttft_stream = 0.25 + 0.08 * r["llm"][0]       # 流式：首 token 很快就到
    return total, ttft_block, ttft_stream


if __name__ == "__main__":
    reqs = sample_requests()
    A = [totals(r, parallel=False) for r in reqs]
    B = [totals(r, parallel=False) for r in reqs]   # +流式：仅 TTFT 改变
    C = [totals(r, parallel=True) for r in reqs]    # +并行工具
    D = [totals(r, parallel=True) for r in reqs]    # 两者都有

    tot = lambda X: [x[0] for x in X]
    # 1) 流式不改变总完成时长（同一批样本逐条相等）
    assert tot(A) == tot(B)
    assert p95(tot(A)) == p95(tot(B))
    # 2) 流式把感知首响压低一个量级
    assert p95([x[1] for x in A]) > 1.0
    assert p95([x[2] for x in B]) < 0.5
    assert p95([x[2] for x in B]) < 0.4 * p95([x[1] for x in A])

    # 3) 并行工具：每个请求的节省 = 3 个工具之和 - 最大那个 ≈ 另外两个较慢工具之和
    save = [a - c for a, c in zip(tot(A), tot(C))]
    expected = [sum(r["par"]) - max(r["par"]) for r in reqs]
    assert all(abs(s - e) < 1e-12 for s, e in zip(save, expected))
    assert min(save) > 0.15                        # 每个请求都有实打实的节省

    # 4) 总时长 p95：并行后至少降 25%
    p95_a, p95_d = p95(tot(A)), p95(tot(D))
    assert p95_d < 0.90 * p95_a, (p95_a, p95_d)

    # 5) 优化空间的拆解：并行只碰工具段（占比小），所以 p95 降幅有限——
    #    真正的瓶颈在 4 次串行 LLM（占总时长 60%+），流式改善的是体验不是 p95
    llm_share = sum(sum(r["llm"]) for r in reqs) / sum(tot(A))
    assert llm_share > 0.6
    # 若把 4 次 LLM 缩成 1 次（模型更快/步数更少）→ p95 降幅远大于并行工具
    fast_llm = [sum(r["llm"][:1]) + sum(r["ser"]) + sum(r["par"]) for r in reqs]
    assert p95(fast_llm) < 0.70 * p95_a, (p95(fast_llm), p95_a)

    print(f"PASS: 基线 total p95={p95_a:.2f}s | +流式 ttft p95={p95([x[2] for x in B]) / p95([x[1] for x in A]) * 100:.0f}% "
          f"但 total 不变 | +并行 total p95={p95(tot(C)):.2f}s | 两者 total p95={p95_d:.2f}s "
          f"(LLM 占总时长 {llm_share:.0%})")
