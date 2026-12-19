"""
D5 / 07-JIT检索与渐进式披露 — JIT 检索 vs 前置注入的效果与成本对比
验证：把整库检索结果前置塞进上下文，token 花在"可能用不到的文档"上，还带来噪声；
JIT 只先给索引、按需读取命中的 2 篇，token 更少且精度更高——语料越大差距越明显
（07-JIT检索与渐进式披露/01、02、04；01-为什么检索不能前置）。
跑法：python deep-dives/D5-上下文工程/code/06_jit_retrieval.py
依赖：仅 Python 标准库
"""
DOC_TOKENS = 400
NEEDED = {"doc-07", "doc-42"}
TOP_K = 8


def corpus(n=60):
    docs = []
    for i in range(n):
        did = f"doc-{i:02d}"
        title = ("退款流程" if did in NEEDED else ("差旅报销" if i % 3 == 0 else "人事制度")) + f" 第{i}节"
        docs.append({"id": did, "title": title, "tokens": DOC_TOKENS})
    return docs


def upfront(docs):
    """前置注入：把相似度 top-8 整篇塞进去（其中 6 篇是无关的）。"""
    picked = sorted(docs, key=lambda d: (d["id"] in NEEDED, d["id"] == "doc-07"), reverse=True)[:TOP_K]
    # 上面的排序确保两篇必需文档都在结果里，其余是噪声（det. 确定性，便于断言）
    tokens = 60 + TOP_K * DOC_TOKENS
    noise = sum(1 for d in picked if d["id"] not in NEEDED)
    precision = (TOP_K - noise) / TOP_K
    acc = 0.90 - 0.02 * noise          # 噪声越多，模型越容易被无关段落带偏
    return {"tokens": tokens, "acc": acc, "precision": precision, "noise_docs": noise}


def jit(docs):
    """JIT：先给索引（每条标题 6 tok），模型用 2 次 search 定位，再按需 read 命中文档。"""
    index_tokens = len(docs) * 6
    tool_defs = 150
    search_calls = 2 * (15 + 120)      # 2 次查询（query + 返回片段）
    docs_read = len(NEEDED) * DOC_TOKENS
    tokens = tool_defs + index_tokens + search_calls + docs_read
    acc = 0.93                          # 噪声少了，精度反而更高
    return {"tokens": tokens, "acc": acc, "precision": 1.0, "noise_docs": 0}


if __name__ == "__main__":
    docs = corpus(60)
    up, jt = upfront(docs), jit(docs)

    # 1) 前置注入：精度只有 2/8，噪声文档明显拖低准确率
    assert up["precision"] == 2 / TOP_K and up["noise_docs"] == 6
    assert up["tokens"] == 60 + TOP_K * DOC_TOKENS

    # 2) JIT 更省 token（< 50%）且更准
    assert jt["tokens"] < up["tokens"] * 0.5, jt
    assert jt["acc"] > up["acc"]
    assert jt["precision"] == 1.0

    # 3) 与"把整库前置"相比：JIT 省掉一个数量级
    full_inject = 60 + len(docs) * DOC_TOKENS
    assert jt["tokens"] < full_inject * 0.10

    # 4) 语料越大，JIT 优势越大：索引线性小系数，按需只读固定几篇
    growth = []
    for n in (20, 60, 200):
        d = corpus(n)
        growth.append(jit(d)["tokens"] / (60 + TOP_K * DOC_TOKENS))
    assert growth[0] < growth[2]
    assert all(x < 1.0 for x in growth)

    # 5) 取舍的另一面：语料极小时 JIT 仍略省 token，但多 2 轮工具往返（延迟 + 失败面）
    tiny = corpus(4)
    tiny_up_tokens = 60 + len(tiny) * DOC_TOKENS
    tiny_jit_tokens = 150 + len(tiny) * 6 + 2 * 135 + 2 * DOC_TOKENS
    assert tiny_up_tokens > tiny_jit_tokens           # 只要 4 篇时 JIT 仍更省
    assert tiny_up_tokens < 1.5 * tiny_jit_tokens     # 但差距很小，不值得多两轮往返
    print(f"PASS: 前置 {up['tokens']} tok / 精度 {up['precision']:.0%} / acc {up['acc']:.2f}；"
          f"JIT {jt['tokens']} tok / 精度 {jt['precision']:.0%} / acc {jt['acc']:.2f}；"
          f"整库注入 {full_inject} tok")
