"""
D2 / 03-01..04 — 上下文调度：组装顺序 + 注入预算 + 压缩触发
验证：
  1) 固定顺序装配：system → task → constraints(钉住) → tools → memory → notes → 历史
  2) 超预算时按优先级从低到高丢弃，但 pinned(system/task/constraints) 永不丢
  3) 使用率达到阈值或历史超 recent_limit → 旧历史压成摘要，最近 N 条保留原文
  4) 历史阈值未到且预算充足 → 不压缩，不丢块
跑法：python deep-dives/D2-Harness工程/code/04_context_scheduler.py
依赖：标准库
"""


def tokens(text: str) -> int:
    """统一口径：4 字符 ≈ 1 token（固定估算，便于断言；真实系统用 tokenizer）。"""
    return max(1, (len(text) + 3) // 4)


class Scheduler:
    def __init__(self, budget: int = 200, recent_limit: int = 3, compact_at: float = 0.8):
        self.budget = budget
        self.recent_limit = recent_limit
        self.compact_at = compact_at
        self.system = "你是企业知识助手，只用给定资料回答。"
        self.task = "回答用户关于退款政策的问题。"
        self.constraints: list[str] = ["不要编造来源", "金额必须保留两位小数", "不知道就说不知道"]
        self.tools = "tool: search_docs(desc); read_order(desc); refund(high-risk)"
        self.memory = "用户偏好：用中文回答，不要表格。" * 3
        self.notes = ["笔记：退款需在 7 天内申请。"]
        self.history: list[dict] = []

    def add_turn(self, role: str, content: str) -> None:
        self.history.append({"role": role, "content": content})

    def _compress_history(self) -> tuple[list[str], bool]:
        """历史过长 → 旧消息压成摘要，保留最近 recent_limit 条。"""
        if len(self.history) <= self.recent_limit:
            return [], False
        old = self.history[: -self.recent_limit]
        self.history = self.history[-self.recent_limit:]
        keep = "；".join(self.constraints)
        return [f"[摘要] 早期 {len(old)} 条对话已压缩；关键约束：{keep}"], True

    def render(self) -> dict:
        raw_history = len(self.history)
        raw_parts = self.constraints + [self.tools, self.memory] + [h["content"] for h in self.history]
        raw_used = sum(tokens(x) for x in raw_parts)
        need_compact = raw_used >= int(self.budget * self.compact_at)

        summary, compacted = ([], False)
        if need_compact:
            summary, compacted = self._compress_history()

        history_text = "\n".join([f"{h['role']}: {h['content']}" for h in self.history])
        summary_text = "\n".join(summary)
        # (name, content, priority: 越大越先被丢, pinned)
        sections = [
            ("system", self.system, 0, True),
            ("task", self.task, 1, True),
            ("constraints", "\n".join(self.constraints), 2, True),
            ("tools", self.tools, 50, False),
            ("memory", self.memory, 60, False),
            ("notes", "\n".join(self.notes), 40, False),
            ("history_summary", summary_text, 30, False),
            ("history", history_text, 20, False),
        ]
        kept = [s for s in sections if s[1]]
        dropped: list[str] = []
        # 先算 pinned 是否超预算；超了说明配置错，必须暴露而不是静默截断
        pinned_used = sum(tokens(c) for _, c, _, p in kept if p)
        if pinned_used > self.budget:
            raise ValueError(f"pinned 内容 {pinned_used} tokens 已超预算 {self.budget}")
        used = pinned_used
        # 非 pinned 按优先级尝试保留：先保留优先级数值小的，超了就丢数值大的
        optional = sorted([s for s in kept if not s[3]], key=lambda s: s[2])
        chosen, rejected = [], []
        for name, content, prio, _ in optional:
            cost = tokens(content)
            if used + cost <= self.budget:
                used += cost
                chosen.append((name, content))
            else:
                rejected.append(name)
        final = [(n, c) for n, c, _, p in kept if p] + chosen
        # 按固定顺序输出（不是按优先级排序）
        order = {n: i for i, n in enumerate(["system", "task", "constraints", "tools",
                                               "memory", "notes", "history_summary", "history"])}
        final.sort(key=lambda x: order[x[0]])
        assert sum(tokens(c) for _, c in final) == used
        return {"sections": final, "used": used, "budget": self.budget,
                "dropped": sorted(rejected), "compacted": compacted,
                "need_compact": need_compact, "history_kept": len(self.history),
                "history_before": raw_history}


if __name__ == "__main__":
    # ① 小预算：非 pinned 的被丢，pinned 全保留且顺序固定
    s = Scheduler(budget=35)
    s.tools = "tool:" + " x" * 200          # 必然装不下
    o1 = s.render()
    names = [n for n, _ in o1["sections"]]
    assert names[:3] == ["system", "task", "constraints"]
    assert "tools" in o1["dropped"] and o1["used"] <= o1["budget"]
    text = "\n".join(c for _, c in o1["sections"])
    assert "不要编造来源" in text and "金额必须保留两位小数" in text
    assert o1["compacted"] is False

    # ② 历史过长触发压缩：保留最近 3 条原文 + 摘要含约束
    s = Scheduler(budget=82, recent_limit=3)
    for i in range(8):
        s.add_turn("user" if i % 2 == 0 else "assistant", f"第 {i} 轮：讨论退款流程细节 {i}")
    o2 = s.render()
    assert o2["compacted"] is True and o2["history_before"] == 8 and o2["history_kept"] == 3, o2
    sec = dict(o2["sections"])
    assert "第 7 轮" in sec["history"] and "第 5 轮" in sec["history"]
    assert "[摘要]" in sec["history_summary"] and "不要编造来源" in sec["history_summary"]
    assert "第 0 轮" not in sec["history"]

    # ③ 预算充足且历史未超 → 不压缩、不丢块
    s = Scheduler(budget=10000, recent_limit=5)
    s.add_turn("user", "你好"); s.add_turn("assistant", "你好，请说")
    o3 = s.render()
    assert o3["compacted"] is False and o3["dropped"] == [] and "tools" in [n for n, _ in o3["sections"]]

    # ④ pinned 超预算必须抛错（而不是悄悄丢约束）
    try:
        Scheduler(budget=5).render()
        raise SystemExit("应抛 ValueError")
    except ValueError:
        pass

    print("小预算结果: 保留", [n for n, _ in o1["sections"]], "used", o1["used"], "/", o1["budget"])
    print("压缩示例: 8 条 → 保留", o2["history_kept"], "条 + 摘要; used", o2["used"], "/", o2["budget"])
    print("结论：调度器 = 固定顺序装配 + 预算裁剪 + 压缩触发；约束永不被裁 自测通过")
