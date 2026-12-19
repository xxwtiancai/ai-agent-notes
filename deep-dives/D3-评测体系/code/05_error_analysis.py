"""
D3 / 05-02-03-04 — 错误分析：读轨迹 → 归类 → 找最大失败簇 → 给修复动作
验证：
  1) 只用轨迹可观测量做归类（重复调用 / 工具错误 / 被拒 / 无引用 / 超长步骤）
  2) 归一化到固定类目，输出失败簇分布与最大簇
  3) 最大失败簇必须映射到一条可执行修复（而不是「模型不行」）
跑法：python deep-dives/D3-评测体系/code/05_error_analysis.py
依赖：标准库
"""
from collections import Counter

# 轨迹的观测摘要（真实系统从事件日志/可观测平台聚合得到这些字段）
TRACES = [
    {"id": "T00", "success": True,  "max_repeat": 2, "tool_errors": 0, "denied": 0, "steps": 4, "cited": True},
    {"id": "T01", "success": True,  "max_repeat": 1, "tool_errors": 1, "denied": 0, "steps": 5, "cited": True},
    {"id": "T02", "success": True,  "max_repeat": 2, "tool_errors": 0, "denied": 0, "steps": 3, "cited": True},
    {"id": "T03", "success": False, "max_repeat": 4, "tool_errors": 0, "denied": 0, "steps": 7, "cited": False},
    {"id": "T04", "success": False, "max_repeat": 3, "tool_errors": 1, "denied": 0, "steps": 6, "cited": True},
    {"id": "T05", "success": False, "max_repeat": 3, "tool_errors": 0, "denied": 0, "steps": 8, "cited": True},
    {"id": "T06", "success": False, "max_repeat": 1, "tool_errors": 3, "denied": 0, "steps": 5, "cited": True},
    {"id": "T07", "success": False, "max_repeat": 1, "tool_errors": 2, "denied": 0, "steps": 6, "cited": False},
    {"id": "T08", "success": False, "max_repeat": 1, "tool_errors": 0, "denied": 1, "steps": 4, "cited": True},
    {"id": "T09", "success": False, "max_repeat": 2, "tool_errors": 1, "denied": 0, "steps": 5, "cited": False},
    {"id": "T10", "success": False, "max_repeat": 2, "tool_errors": 0, "denied": 0, "steps": 5, "cited": False},
    {"id": "T11", "success": False, "max_repeat": 2, "tool_errors": 1, "denied": 0, "steps": 9, "cited": True},
]

# 类目 → 修复动作（必须有下一动作；"模型不行" 不是修复）
FIXES = {
    "invalid_loop": "加重复调用检测 + 三档恢复（提示换思路→重规划→交人工）",
    "tool_error":   "工具层加校验/幂等重试/超时熔断，并检查错误信息可行动性",
    "permission":   "核对权限/审批路径：是策略过严还是缺审批兜底",
    "hallucination": "强制引用与检索校验；评测集加 must_include 断言",
    "context_drift": "步骤过长触发压缩/重检索/状态外部化，并加目标保活",
    "ok":           "无需修复",
}


def classify(t: dict) -> str:
    """从可观测字段归类；顺序 = 先结构性失败，再工具，再安全，再内容，最后上下文漂移。"""
    if t["success"]:
        return "ok"
    if t["max_repeat"] >= 3:
        return "invalid_loop"
    if t["tool_errors"] >= 2:
        return "tool_error"
    if t["denied"] >= 1:
        return "permission"
    if not t["cited"]:
        return "hallucination"
    if t["steps"] >= 8:
        return "context_drift"
    return "unknown"


if __name__ == "__main__":
    labels = {t["id"]: classify(t) for t in TRACES}
    dist = Counter(labels.values())
    assert "unknown" not in dist, labels
    assert dist == Counter({"invalid_loop": 3, "tool_error": 2, "hallucination": 2,
                            "permission": 1, "context_drift": 1, "ok": 3}), dist
    failures = sum(v for k, v in dist.items() if k != "ok")
    assert failures == 9 and sum(dist.values()) == 12

    fail_dist = {k: v for k, v in dist.items() if k != "ok"}
    ranked = sorted(fail_dist.items(), key=lambda kv: (-kv[1], kv[0]))
    top, n_top = ranked[0]
    assert top == "invalid_loop" and n_top == 3
    share = round(n_top / failures, 3)
    assert share == round(1 / 3, 3)

    print("id   label          ")
    for t in TRACES:
        print(f"{t['id']:<4} {labels[t['id']]}")
    print("失败簇分布:", ranked, "| 失败总数:", failures)
    print(f"最大失败簇: {top}（{n_top} 条，占 {share:.0%}）→ 修复动作: {FIXES[top]}")
    print("结论：先修最大失败簇；一次只改一个变量，回评测集验证后再看下一个簇")
