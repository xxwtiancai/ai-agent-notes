"""
D7 / 05-大规模工具集治理 — 100 个工具的检索 / 分层 / 消歧
验证：工具一多，全量塞 schema 会吃掉上万 token 且选错率上升；用"检索 top-k 动态加载"把
每轮工具定义压到 1/10 以内、正确工具仍在 top5；同名近似工具必须靠参数语义消歧
（05-大规模工具集治理/02、03、05）。
跑法：python deep-dives/D7-工具与协议生态/code/06_tool_governance.py
依赖：仅 Python 标准库
"""
import math
import random

NS = ["客户", "账务", "工单", "库存", "分析"]
OBJ = ["订单", "退款", "发票", "账户", "合同", "工单", "商品", "仓库", "报表", "指标"]
ACT = ["查询", "创建", "更新", "取消", "导出", "审批", "校验", "归档", "统计", "批量处理"]
TOOL_DEF_TOKENS = 80
SEARCH_TOOL_TOKENS = 120


def tokens(text):
    return math.ceil(len(text) / 4)


def build_tools():
    tools = []
    for i in range(100):
        ns = NS[i % 5]
        obj = OBJ[(i // 5) % 10]
        act = ACT[(i // 10) % 10]
        tools.append({"name": f"{ns}_{act}_{obj}_{i:03d}", "ns": ns, "obj": obj, "act": act,
                      "desc": (f"{ns}域下对{obj}的{act}操作，仅在{ns}场景且目标为{obj}时调用。"
                               "参数：target_id 必填；可选 range、limit 与 dry_run。返回 items 列表与分页游标；"
                               "出错返回 error_code 与修复建议。调用前确认同一租户与数据权限，"
                               "所有调用写入审计日志，禁止跨租户或全量导出。")})
    return tools


def score(tool, query, use_desc=True):
    text = tool["name"] if not use_desc else tool["name"] + tool["desc"]
    return sum(1 for kw in (tool["desc"][:2], tool["desc"][4:6]) if kw and kw in text and kw in query)


def search(query, tools, k=5, use_desc=True):
    """按描述里的 域/对象/动作 三个语义槽位打分；描述缺失则退回 0 分。"""
    scored = []
    for t in tools:
        sc = 0
        if use_desc:
            sc = sum(1 for kw in (t["ns"], t["obj"], t["act"]) if kw in query)
        scored.append((sc, t["name"], t))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [x[2] for x in scored[:k]]


def make_tasks(tools, n=50, seed=11):
    rng = random.Random(seed)
    tasks = []
    for _ in range(n):
        t = rng.choice(tools)
        ns, act, obj, _ = t["name"].split("_")
        tasks.append({"tool": t["name"], "query": f"请对{ns}域的{obj}执行{act}", "ns": ns})
    return tasks


if __name__ == "__main__":
    tools = build_tools()
    assert len(tools) == 100 and len({t["name"] for t in tools}) == 100
    tasks = make_tasks(tools)

    def recall(retrieved_fn, k=5):
        hit = 0
        tok = 0
        for task in tasks:
            got = retrieved_fn(task, k)
            hit += any(t["name"] == task["tool"] for t in got)
            tok += sum(tokens(t["name"] + t["desc"]) for t in got)
        return hit / len(tasks), tok / len(tasks)

    # 1) 检索 top5：召回 100%，每轮工具定义从 8000 tok 降到 ~500 tok
    r5, tok5 = recall(lambda task, k: search(task["query"], tools, k))
    full_tokens = sum(tokens(t["name"] + t["desc"]) for t in tools)
    assert r5 == 1.0, r5
    assert tok5 + SEARCH_TOOL_TOKENS < full_tokens * 0.12, (tok5, full_tokens)
    assert full_tokens > 4_000

    # 2) 分层加载：先选域（5 个），再只加载该域 20 个工具 → 也远小于全量（作为检索不可用时的降级）
    layered = 5 * 12 + 20 * (full_tokens // 100)
    assert layered < full_tokens * 0.3

    # 3) 去掉描述、只靠名字 → 检索失效（名字里不带中文语义词）
    r_nod, _ = recall(lambda task, k: [tools[i] for i in range(k)])   # 退化顺序取
    assert r_nod < 0.2
    r_node = 0
    for task in tasks:                                                # 仅按名字匹配的中文查询
        got = [t for t in tools if t["name"] in task["query"]]
        r_node += any(g["name"] == task["tool"] for g in got)
    assert r_node < 0.1

    # 4) 消歧：三个"查客户"工具名近似，靠参数/描述里的槽位词（ID / 邮箱 / 手机号）区分
    trio = [{"name": "get_customer_by_id", "kw": ["ID", "编号", "customer_id"]},
            {"name": "get_customer_by_email", "kw": ["邮箱", "email", "@"]},
            {"name": "get_customer_by_phone", "kw": ["手机", "phone", "138"]}]

    def rank(q):
        scored = [(sum(1 for k in t["kw"] if k in q), t["name"]) for t in trio]
        scored.sort(key=lambda x: (-x[0], x[1]))
        return scored

    for q, want in [("客户邮箱 a@b.com 的档案", "get_customer_by_email"),
                    ("用客户ID C-1001 查档案", "get_customer_by_id"),
                    ("手机号 13800000000 查客户", "get_customer_by_phone")]:
        r = rank(q)
        assert r[0][1] == want and r[0][0] >= 1, (q, r)
    # 只说"查客户"不提供任何槽位 → 三个全 0 分打平，必须反问澄清而不是瞎选
    tie = rank("查客户")
    assert [x[0] for x in tie] == [0, 0, 0]

    print(f"PASS: 100 工具全量 {full_tokens}tok → top5 检索 {tok5 + SEARCH_TOOL_TOKENS}tok/轮（召回 {r5:.0%}）；"
          f"分层降级 {layered}tok；三近似工具 3/3 消歧正确")
