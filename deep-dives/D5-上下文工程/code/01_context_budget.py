"""
D5 / 01-上下文构成与预算 — 六类内容的 token 分布统计 + 预算表生成
验证：上下文窗口不是"任务文本 + 一点历史"——工具定义、系统规则等隐形开销占比很高；
预算表必须把六类内容逐项定上限，并按"先动谁"给出超限处置（01-上下文构成与预算/01、02、03、04）。
跑法：python deep-dives/D5-上下文工程/code/01_context_budget.py
依赖：仅 Python 标准库
"""
import json
import math

CLASSES = ["system", "tools", "task", "memory", "history", "reserve"]
WINDOW = 2000
CAP_RATIO = {"system": 0.10, "tools": 0.30, "task": 0.05, "memory": 0.15, "history": 0.25, "reserve": 0.15}
# 超限处置优先级（越靠前越先动）：工具定义可渐进披露，历史可压缩，系统/任务不可动
CUT_ORDER = ["tools", "history", "memory"]
CUT_METHOD = {"tools": "工具定义改渐进披露/按需加载", "history": "摘要压缩最旧轮次",
              "memory": "只保留命中记忆的指针", "reserve": "下调输出上限", "system": "不动", "task": "不动"}


def tokens(text):
    """粗算：4 字符 ≈ 1 token（中文与 JSON 混排的工程口径）。"""
    return math.ceil(len(text) / 4)


def make_usage():
    tools = [{"name": f"query_order_{i}", "description": "查询订单与售后明细：支持按订单号、时间范围、状态过滤，"
                                                    "返回主单、支付流水、物流节点与发票信息。仅当需要具体订单数据时调用，"
                                                    "禁止用于批量导出或跨租户查询。",
              "params": {"order_id": "string 必填", "from": "date", "to": "date",
                         "status": "enum[paid,refunded,closed]"},
              "returns": "{items: Order[]}", "examples": [f"query_order_{i}(order_id='A1001')"],
              "errors": ["NOT_FOUND", "PERMISSION_DENIED"], "side_effects": "none"} for i in range(12)]
    raw = {
        "system": "你是任务执行 Agent，必须遵守规则。" * 30,                    # 150 tok
        "tools": json.dumps(tools, ensure_ascii=False),                        # 工具定义
        "task": "帮我把订单 A1001 的退款处理完并通知客户。" * 3,                # ~40 tok
        "memory": ("历史偏好：客户使用人民币结算，偏好邮件通知。" * 40),         # 记忆注入
        "history": ("用户：查一下订单。助手：好的。工具：返回结果。" * 60),       # 历史对话
    }
    usage = {k: tokens(v) for k, v in raw.items()}
    usage["reserve"] = 400                                                     # 给输出预留
    return usage, raw


def budget_table(usage):
    total = sum(usage.values())
    rows = []
    for c in CLASSES:
        cap = WINDOW * CAP_RATIO[c]
        status = "超限" if usage[c] > cap else "ok"
        rows.append({"class": c, "tokens": usage[c], "cap": cap, "ratio": usage[c] / total, "status": status})
    return {"total": total, "over": max(0, total - WINDOW), "rows": rows}


def plan_cuts(table):
    """按优先级削减：每个超限类先削到自己的上限；总超限量超过各超限类可削量时再压历史。"""
    need = table["over"]
    cuts = []
    for c in CUT_ORDER + ["reserve"]:
        if need <= 0:
            break
        row = next(r for r in table["rows"] if r["class"] == c)
        room = int(row["tokens"] - row["cap"])
        if room <= 0 and c != "history":
            continue
        if c == "history" and room <= 0:
            room = int(row["tokens"] * 0.5)       # 缓冲：历史最多再压一半
        take = min(room, need)
        if take > 0:
            cuts.append({"class": c, "cut": take, "method": CUT_METHOD[c]})
            need -= take
    return {"cuts": cuts, "remaining_over": need}


if __name__ == "__main__":
    usage, raw = make_usage()
    assert set(usage) == set(CLASSES)
    assert sum(usage.values()) == sum(tokens(v) for k, v in raw.items()) + 400

    # 1) 隐形开销：工具定义（还没说一句话就占掉的）是最大单项，占比 > 35%
    table = budget_table(usage)
    tools_row = next(r for r in table["rows"] if r["class"] == "tools")
    assert tools_row["ratio"] > 0.35, table["rows"]
    assert tools_row["tokens"] > usage["task"] * 10

    # 2) 预算表：总额超窗，且明确标出哪些类超限（工具定义与输出预留是重灾区）
    assert table["total"] == sum(usage.values()) and table["over"] == table["total"] - WINDOW > 50
    over = [r["class"] for r in table["rows"] if r["status"] == "超限"]
    assert "tools" in over and "reserve" in over, over
    assert abs(sum(r["cap"] for r in table["rows"]) - WINDOW) < 1e-9

    # 3) 处置方案：不碰 system/task/内存注入里已命中的必需项，先削工具定义
    plan = plan_cuts(table)
    assert plan["remaining_over"] == 0
    assert plan["cuts"][0]["class"] == "tools"
    assert sum(c["cut"] for c in plan["cuts"]) == table["over"]
    assert all(c["class"] in ("tools", "history", "memory", "reserve") for c in plan["cuts"])

    # 4) 按方案削减后回到窗内
    after = {r["class"]: r["tokens"] for r in table["rows"]}
    for c in plan["cuts"]:
        after[c["class"]] -= c["cut"]
    assert sum(after.values()) <= WINDOW
    assert after["system"] == usage["system"] and after["task"] == usage["task"]   # 核心内容不动

    # 5) 反面：不做预算直接全塞 → 超窗 15%，且最先被截断的往往是尾部关键信息
    assert table["total"] / WINDOW - 1 > 0.05
    print(f"PASS: 总额 {table['total']}tok/{WINDOW}（超 {table['over']}）；工具定义 {tools_row['tokens']}tok "
          f"占 {tools_row['ratio']:.0%}；削减方案 {[(c['class'], c['cut']) for c in plan['cuts']]}")
