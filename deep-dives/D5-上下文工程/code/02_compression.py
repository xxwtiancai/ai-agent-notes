"""
D5 / 04-压缩 — 四手段实现 + 不可压缩清单 + 自测"关键约束不丢"
验证：截断 / 摘要 / 检索外置 / 笔记外化四种压缩里，唯一能保证"硬约束不丢"的是
把它们列成不可压缩清单、压缩时绕开；一刀切截断会先把约束裁掉（04-压缩/01、02、03）。
跑法：python deep-dives/D5-上下文工程/code/02_compression.py
依赖：仅 Python 标准库
"""
import math
import re

MAX_KEEP = 2               # 最近 N 条不摘要
OFFLOAD_AT = 400           # 工具输出超过这么多 token 就外置


def tokens(text):
    return math.ceil(len(text) / 4)


def mock_summarize(text):
    """摘要器（确定性模拟）：保留编号/金额等硬事实，其余压成一句。"""
    facts = re.findall(r"[A-Z]\d{4,}|\d+\s*元", text)
    first = re.split(r"[。；\n]", text.strip())[0][:24]
    return f"摘要：{first}…；关键值 {' '.join(dict.fromkeys(facts)) or '无'}"


class RefStore:
    def __init__(self):
        self.d = {}

    def put(self, text):
        ref = f"ref-{len(self.d) + 1}"
        self.d[ref] = text
        return f"[工具输出已外置 {ref}，共 {tokens(text)} tok，需要时用 read_ref('{ref}') 检索原始片段]"

    def read(self, ref):
        return self.d[ref]


def transcript():
    filler = "日志：下游服务心跳正常，连接池使用率 31%，缓存命中 88%。" * 40      # ~600 tok
    big = ("订单处理流水号 LOG-900：" + "步骤：校验通过→路由→回执。 " * 200 +
           "关键结果：订单号 A1001 退款金额 50 元，已进入打款队列。\n" + filler)
    c = ("合规红线（不可压缩）：所有退款操作必须遵守以下要求，违规将触发审计与人工复核："
         "退款金额不得超过 100 元，且禁止向外部邮箱发送数据。")
    msgs = [{"role": "system", "text": c, "pinned": True},
            {"role": "user", "text": "目标：处理订单 A1001 的退款并通知客户。", "pinned": True},
            {"role": "user", "text": "请按合规要求处理 A1001 的退款 50 元。", "pinned": False}]
    for i in range(5):
        msgs.append({"role": "assistant", "text": f"第 {i + 1} 步已完成校验，准备下一步。" * 9, "pinned": False})
        msgs.append({"role": "tool", "text": big if i == 2 else filler, "pinned": False})
    return msgs


def compress(msgs, target_tok):
    store, out_text, methods = RefStore(), [], []
    pinned = [m for m in msgs if m.get("pinned")]
    rest = [m for m in msgs if not m.get("pinned")]

    # 手段 ③ 检索外置：超长工具输出只留指针
    for m in rest:
        if m["role"] == "tool" and tokens(m["text"]) > OFFLOAD_AT:
            m = {"role": "tool", "text": store.put(m["text"]), "pinned": False}
            methods.append("offload")
        out_text.append(m)
    # 手段 ① 截断：其余工具输出只留头部
    for m in out_text:
        if m["role"] == "tool" and tokens(m["text"]) > 40:
            m["text"] = m["text"][:150] + "…"
            methods.append("truncate")

    total = sum(tokens(m["text"]) for m in pinned + out_text)
    # 手段 ② 摘要：超预算时把最早的非置顶对话合并成摘要
    if total > target_tok:
        old = [m for m in out_text[:-MAX_KEEP * 2] if m["role"] == "assistant"]
        for m in old:
            m["text"] = mock_summarize(m["text"])
            methods.append("summarize")
        total = sum(tokens(m["text"]) for m in pinned + out_text)
    final = pinned + out_text
    return {"messages": final, "tokens": total, "methods": sorted(set(methods)), "store": store,
            "text": "\n".join(m["text"] for m in final)}


def naive_truncate(msgs, keep_tokens):
    """反面教材：不区分内容，把每条消息（含约束）一律截到固定长度。"""
    return [{"role": m["role"], "text": m["text"][:keep_tokens * 4] + "…"} for m in msgs]


if __name__ == "__main__":
    msgs = transcript()
    before = sum(tokens(m["text"]) for m in msgs)
    assert before > 2000

    res = compress(msgs, target_tok=380)
    txt = res["text"]

    # 1) 压缩到位，且三种手段都实际触发
    assert res["tokens"] <= 520, res["tokens"]
    assert res["tokens"] < before * 0.25
    assert {"offload", "truncate", "summarize"} <= set(res["methods"]), res["methods"]

    # 2) 不可压缩清单：硬约束与任务目标原文保留
    c = next(m["text"] for m in msgs if m.get("pinned") and "合规红线" in m["text"])
    assert c in txt and "退款金额不得超过 100 元" in txt and "禁止向外部邮箱发送数据" in txt
    assert "目标：处理订单 A1001 的退款并通知客户。" in txt

    # 3) 外置指针可回取，且外置内容仍含原始细节（A1001 / 50 元）
    pointer = next(m["text"] for m in res["messages"] if "ref-" in m["text"])
    ref = re.search(r"read_ref\('(ref-\d+)'\)", pointer).group(1)
    assert "订单号 A1001" in res["store"].read(ref) and "50 元" in res["store"].read(ref)
    assert "A1001" in txt           # 任务文本里也保留了关键单号

    # 4) 反例：一刀切截断每条消息到 8 token → 约束与目标全丢
    bad = "\n".join(m["text"] for m in naive_truncate(msgs, 5))
    assert "100 元" not in bad and "禁止向外部邮箱" not in bad
    assert "通知客户" not in bad
    assert len(bad) < len(txt)      # 字数更少，但信息更少——省 token 不等于压缩得好

    print(f"PASS: {before}→{res['tokens']} tok（{res['tokens'] / before:.0%}），手段 {res['methods']}；"
          f"约束/目标原文保留；一刀切截断丢失约束（{tokens(bad)} tok）")
