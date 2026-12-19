"""
D9 / 04-预算护栏 — 预警 + 硬上限 + 降级策略
验证：预算护栏必须是"事前预估 + 拒绝"，不是"事后发现超支"：过了预警线先降级模型，
任何情况下累计花费都不越过硬上限，被拒时返回可解释的降级结果（04-预算护栏/01、02、03）。
跑法：python deep-dives/D9-成本与性能/code/05_budget_guard.py
依赖：仅 Python 标准库
"""
MODEL_COST = {"big": 0.012, "small": 0.002}   # 单次调用预估成本（USD，示例）
WARN_AT = 0.8


class BudgetGuard:
    def __init__(self, task_cap, user_cap, warn_at=WARN_AT):
        self.task_cap, self.user_cap, self.warn_at = task_cap, user_cap, warn_at
        self.task_spent = 0.0
        self.user_spent = 0.0
        self.events = []          # (kind, ratio, detail)
        self.used_models = []

    def new_task(self):
        self.task_spent = 0.0

    def ratio(self):
        return max(self.task_spent / self.task_cap, self.user_spent / self.user_cap)

    def begin_call(self, requested_model, est=None):
        """返回 (实际模型, 预估成本)；不够预算则返回 (None, 拒绝原因)。"""
        model = requested_model
        est = MODEL_COST[model] if est is None else est
        if self.ratio() >= self.warn_at:
            if model == "big":
                self.events.append(("warn+downgrade", round(self.ratio(), 2), "big->small"))
                model, est = "small", MODEL_COST["small"]
            else:
                self.events.append(("warn", round(self.ratio(), 2), model))
        if self.task_spent + est > self.task_cap:
            self.events.append(("deny", round(self.ratio(), 2), "task_cap"))
            return None, "task_cap"
        if self.user_spent + est > self.user_cap:
            self.events.append(("deny", round(self.ratio(), 2), "user_cap"))
            return None, "user_cap"
        return model, est

    def commit(self, model, est):
        self.task_spent += est
        self.user_spent += est
        self.used_models.append(model)


def run_task(guard, max_steps=30, model="big"):
    steps = 0
    for _ in range(max_steps):
        chosen, est = guard.begin_call(model)
        if chosen is None:
            return {"status": "degraded_partial", "steps": steps, "reason": est}
        guard.commit(chosen, est)
        steps += 1
    return {"status": "completed", "steps": steps, "reason": None}


if __name__ == "__main__":
    g = BudgetGuard(task_cap=0.05, user_cap=0.08)

    # 任务 1：8 次调用内就会撞到任务级硬上限
    r1 = run_task(g)
    assert r1["status"] == "degraded_partial" and r1["reason"] == "task_cap"
    assert g.task_spent <= g.task_cap + 1e-12, g.task_spent
    assert abs(g.task_spent - 0.05) < 1e-12          # 恰好贴着上限，不越线

    kinds = [e[0] for e in g.events]
    assert "warn+downgrade" in kinds and "deny" in kinds
    assert g.used_models[:4] == ["big"] * 4 and g.used_models[-1] == "small"  # 超预警后降级
    # 被拒的那次如果执行了就会越线（证明拒绝发生在花钱之前）
    assert g.task_spent + MODEL_COST["big"] > g.task_cap
    assert g.task_spent + MODEL_COST["small"] > g.task_cap

    # 任务 2：任务级还没满，但用户级上限先到 → 拒绝原因必须是 user_cap
    spent1, used1 = g.task_spent, list(g.used_models)
    g.new_task()
    g.events.clear()
    r2 = run_task(g)
    assert r2["status"] == "degraded_partial" and r2["reason"] == "user_cap"
    assert g.task_spent < g.task_cap                       # 确实不是任务级先撞线
    assert g.user_spent <= g.user_cap + 1e-12
    assert abs(g.user_spent - 0.08) < 1e-12

    # 任务 3：用户额度已用尽，第一步就被拒，零花费
    g.new_task()
    spent_before = g.user_spent
    r3 = run_task(g)
    assert r3["status"] == "degraded_partial" and r3["steps"] == 0
    assert g.user_spent == spent_before

    # 充裕预算下不误伤：正常完成、不触发降级
    g2 = BudgetGuard(task_cap=1.0, user_cap=2.0)
    r4 = run_task(g2, max_steps=3)
    assert r4["status"] == "completed" and g2.used_models == ["big"] * 3
    assert g2.events == []

    print(f"PASS: 任务1 spent=${spent1:.3f}(cap 0.05) 降级 {used1.count('small')} 次；"
          f"任务2 由 user_cap 拦住，总花费 ${g.user_spent:.3f}；拒绝均在扣费前")
