"""
D10 / 06-垂直Agent的共性 — 跨场景的失败模式对比
验证：五个垂直场景的失败模式可以摆进同一张矩阵对比，从而回答"共性是什么、各自病在哪"；
下面用的是**合成示例占比**（用于演示对比方法，不是实测统计），结论以矩阵计算结果为准（06/03）。
跑法：python deep-dives/D10-垂直Agent深潜/code/06_vertical_common.py
依赖：仅 Python 标准库
"""

DOMAINS = ["编码Agent", "计算机使用", "深度研究", "客服Agent", "运维Agent"]
MODES = ["目标漂移", "工具/环境错误", "权限越界", "验证缺失", "上下文溢出"]
# 每行 = 该场景失败中各种模式的占比（%），行内合计 100 —— 合成示例数据
MATRIX = {
    "编码Agent":  [15, 25, 10, 20, 30],
    "计算机使用": [30, 35, 10, 15, 10],
    "深度研究":   [25, 15, 5, 35, 20],
    "客服Agent":  [15, 15, 40, 25, 5],
    "运维Agent":  [10, 25, 35, 15, 15],
}
SEVERITY = {"目标漂移": 3, "工具/环境错误": 3, "权限越界": 5, "验证缺失": 4, "上下文溢出": 4}
REMEDY = {
    "目标漂移": "目标/验收标准常驻头部 + 长任务检查点（见 D5·09）",
    "工具/环境错误": "重试+幂等+熔断 + 元素定位重试（见 D7·07、D10·02）",
    "权限越界": "任务级最小权限 + 高危审批门（见 D6·03、D10·05）",
    "验证缺失": "结果必须用可执行断言/测试/引用校验（见 D10·01、03）",
    "上下文溢出": "分层记忆 + 笔记外化 + 压缩保约束（见 D5·04、D6）",
}


def column_totals(matrix):
    return {m: sum(row[j] for row in matrix.values()) for j, m in enumerate(MODES)}


def risk_scores(matrix):
    """场景风险分 = Σ 占比% × 严重度（权重），用于跨场景比较"最该先治理谁"。"""
    return {d: round(sum(row[j] * SEVERITY[m] for j, m in enumerate(MODES)) / 100, 2)
            for d, row in matrix.items()}


if __name__ == "__main__":
    # 1) 数据合法性：每行归一化、矩阵完整
    for d, row in MATRIX.items():
        assert len(row) == len(MODES) and sum(row) == 100, (d, sum(row))
    assert len(MATRIX) == 5 and set(REMEDY) == set(MODES)

    cols = column_totals(MATRIX)
    total = sum(cols.values()) == 500
    ranked = sorted(cols.items(), key=lambda kv: -kv[1])
    # 2) 跨场景共性问题：工具/环境错误 与 验证缺失 占据前两名，合计占全部失败 44%
    assert ranked[0][0] == "工具/环境错误" and ranked[0][1] == 115
    assert ranked[1][0] == "验证缺失" and ranked[1][1] == 110
    top2_share = (ranked[0][1] + ranked[1][1]) / 500
    assert 0.40 < top2_share < 0.50, top2_share
    # 最少见的是"上下文溢出"——但它在编码 Agent 里是单项最高（结构性场景差异）
    assert ranked[-1][0] == "上下文溢出"
    ctx_idx = MODES.index("上下文溢出")
    assert MATRIX["编码Agent"][ctx_idx] == 30 and max(MATRIX["编码Agent"]) == 30

    # 3) 场景病根：权限越界高度集中在 客服+运维（75%），其他场景几乎不吃这个亏
    perm_idx = MODES.index("权限越界")
    perm_conc = (MATRIX["客服Agent"][perm_idx] + MATRIX["运维Agent"][perm_idx]) / cols["权限越界"]
    assert perm_conc >= 0.7
    assert MATRIX["深度研究"][perm_idx] == 5    # 研究 Agent 的痛点在验证缺失（35）

    # 4) 风险分：权限重的场景更危险 → 运维/客服居前二；研究/编码分数更低
    risk = risk_scores(MATRIX)
    top_risk = sorted(risk.items(), key=lambda kv: -kv[1])
    assert {top_risk[0][0], top_risk[1][0]} == {"客服Agent", "运维Agent"}, risk
    assert risk["深度研究"] < risk["运维Agent"] and risk["编码Agent"] < risk["客服Agent"]

    # 5) 共性 → 通用治理清单：每个模式都有对应处置，前二共性项各有明确落点
    for m in MODES:
        assert len(REMEDY[m]) > 10
    assert "重试" in REMEDY["工具/环境错误"] and "断言" in REMEDY["验证缺失"]

    print("PASS: 10 个占比全部归一化；共性前二 = " +
          " / ".join(f"{k} {v / 5:.0f}%" for k, v in ranked[:2]) +
          f"（合计 {top2_share:.0%}）；权限越界集中度 {perm_conc:.0%}；风险分前二 {[k for k, _ in top_risk[:2]]}")
    for d, r in sorted(risk.items(), key=lambda kv: -kv[1]):
        print(f"  {d:<8} 风险分 {r:5.2f}  最大单项 = {MODES[MATRIX[d].index(max(MATRIX[d]))]} ({max(MATRIX[d])}%)")
