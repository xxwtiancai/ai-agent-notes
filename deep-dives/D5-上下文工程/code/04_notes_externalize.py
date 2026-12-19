"""
D5 / 05-结构化笔记与状态外部化 — 结构化笔记 + 上下文只留指针
验证：把长任务状态写进结构化笔记（目标/进度/待办/决策/关键值），上下文里只放指针与
一句摘要，token 用量就不随任务变长而膨胀，且笔记可被按需解析、更新带版本（05/01、03、04）。
跑法：python deep-dives/D5-上下文工程/code/04_notes_externalize.py
依赖：仅 Python 标准库
"""
import math

POINTER = "notes://task-1"
FIELDS = ["goal", "progress", "todo", "decisions", "key_facts"]


def tokens(text):
    return math.ceil(len(text) / 4)


class Notes:
    def __init__(self):
        self.fields = {f: {"text": "", "rev": 0} for f in FIELDS}
        self.history = []

    def update(self, field, text):
        assert field in self.fields
        cur = self.fields[field]
        new_rev = cur["rev"] + 1
        self.history.append((field, new_rev, cur["text"]))   # 保留旧版本可审计/可纠错
        cur["text"], cur["rev"] = text, new_rev
        return new_rev

    def render_context(self):
        """上下文只放指针 + 极短摘要（字段名、版本、字数），不放正文。"""
        brief = "; ".join(f"{f}#v{self.fields[f]['rev']}({len(self.fields[f]['text'])}字)"
                          for f in FIELDS if self.fields[f]["rev"])
        return (f"[结构化笔记 {POINTER}] {brief}\n"
                f"用法：read_note('{POINTER}', field) 取当前值；写回用 update_note(field, text)")

    def resolve(self, field, since_rev=None):
        cur = self.fields[field]
        return {"value": cur["text"], "rev": cur["rev"], "field": field,
                "stale": since_rev is not None and since_rev != cur["rev"]}


if __name__ == "__main__":
    notes = Notes()
    notes.update("goal", "完成订单 A1001 的退款并把回执写入工单，不得超额。")
    notes.update("todo", "1) 校验订单状态 2) 发起退款 3) 写回执")
    notes.update("key_facts", "订单号 A1001；可退金额 50 元；渠道=人民币")

    # 1) 上下文里只有指针：关键事实在笔记里，不在上下文正文中
    ctx = notes.render_context()
    assert POINTER in ctx and "read_note" in ctx
    assert "A1001" not in ctx and "50 元" not in ctx
    assert tokens(ctx) < 70

    # 2) 指针可按需解析出完整值（带版本）
    r = notes.resolve("key_facts")
    assert "A1001" in r["value"] and r["value"].endswith("人民币") and r["rev"] == 1 and r["stale"] is False

    # 3) 更新带版本、旧版本可追溯：同一字段连改两次，后写覆盖前写但历史留痕
    notes.update("progress", "步骤 1 完成：订单状态=已支付")
    notes.update("progress", "步骤 2 完成：退款 50 元已提交")
    cur = notes.resolve("progress")
    assert cur["rev"] == 2 and "步骤 2" in cur["value"]
    old = [h for h in notes.history if h[0] == "progress"]
    assert old[0][1] == 1 and old[1][1] == 2 and "步骤 1" in old[1][2]   # 存的是被覆盖前的旧值

    # 4) 并发/迟到读：拿旧版本号去读 → 标注 stale，提醒调用方刷新
    stale = notes.resolve("progress", since_rev=1)
    assert stale["stale"] is True and stale["rev"] == 2
    assert notes.resolve("progress", since_rev=2)["stale"] is False

    # 5) 长任务对比：20 步后指针上下文几乎不变，而内联历史线性膨胀
    inline_tokens = 0
    ctx_sizes = []
    for step in range(1, 21):
        notes.update("progress", f"第 {step} 步完成：校验通过并记账，附注详情 " + "明细行；" * 30)
        notes.update("decisions", f"第 {step} 步决定：沿用方案 A，无需人工介入。")
        ctx = notes.render_context()
        ctx_sizes.append(tokens(ctx))
        inline_tokens += tokens(f"第 {step} 步：工具返回结果与助手回复 " + "日志明细；" * 80)

    assert inline_tokens > 1500
    ctx_tokens = tokens(ctx)
    assert max(ctx_sizes) - min(ctx_sizes) <= 40          # 只随版本号/字数微涨
    assert inline_tokens / ctx_tokens > 10                # 至少省一个数量级
    assert notes.resolve("progress")["rev"] == 22         # 初始 2 版 + 循环 20 轮，版本号同步到最新

    print(f"PASS: 指针上下文 {ctx_tokens} tok（20 步内波动 ≤{max(ctx_sizes) - min(ctx_sizes)}）；"
          f"内联历史 {inline_tokens} tok，省 {inline_tokens / ctx_tokens:.0f}×；"
          f"关键事实仅存在于笔记，旧版本可追溯")
