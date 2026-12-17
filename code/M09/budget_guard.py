"""
M09 / 10 — 预算护栏 + 模型路由：预警 → 降级 → 硬上限
验证：成本超限时降级而不是直接报错；路由按多维判据（不止置信度）
跑法：python code/M09/budget_guard.py
依赖：标准库
"""
from __future__ import annotations

CACHE: dict[str, str] = {}


def route(task: dict, latency_sensitive: bool = False, high_stakes: bool = False) -> str:
    """路由判据：任务复杂度 / 延迟 / 失败代价（不是只看置信度）"""
    if high_stakes:
        return "large"
    if latency_sensitive:
        return "small"
    return "large" if task.get("complexity", 0) > 0.7 else "small"


class BudgetGuard:
    def __init__(self, limit: float, warn_at: float = 0.7):
        self.limit, self.warn_at, self.used = limit, warn_at, 0.0

    def spend(self, cost: float) -> str:
        self.used += cost
        ratio = self.used / self.limit
        if ratio >= 1.0:
            return "hard_limit"
        if ratio >= self.warn_at:
            return "warn"
        return "ok"

    def degraded(self, cost: float) -> str:
        """超限时的降级动作（不直接报错）"""
        state = self.spend(cost)
        if state == "hard_limit":
            return "降级：返回中间结果 / 转人工"
        if state == "warn":
            return "预警：提示预算接近上限"
        return "ok"


def cached_call(key: str, fn):
    if key not in CACHE:
        CACHE[key] = fn()
    return CACHE[key]


if __name__ == "__main__":
    print("路由:", route({"complexity": 0.2}), route({"complexity": 0.9}), route({}, high_stakes=True))
    g = BudgetGuard(1.0, warn_at=0.7)
    print(g.degraded(0.5))     # ok
    print(g.degraded(0.3))     # warn
    print(g.degraded(0.5))     # hard_limit → 降级
    assert g.degraded(0.0) == "降级：返回中间结果 / 转人工"

    calls = {"n": 0}
    def expensive(): calls["n"] += 1; return "结果"
    print(cached_call("k1", expensive), cached_call("k1", expensive), "调用次数:", calls["n"])
    assert calls["n"] == 1
    print("\n自测通过：预算三级 + 降级 + 缓存复用 + 多维路由")
