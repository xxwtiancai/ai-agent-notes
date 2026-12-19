"""
D7 / 02-工具设计ACI — 好工具 vs 坏工具的对照（命名 / 参数 / 错误 / 输出）
验证：工具是 Agent-Computer Interface，它的形状直接改变模型的选择正确率、错误恢复率和
上下文开销——同一组能力，好 ACI 选择准确率显著更高、错误可自愈、输出只占零头（02/01、02、04、05）。
跑法：python deep-dives/D7-工具与协议生态/code/02_tool_aci.py
依赖：仅 Python 标准库
"""
import random

TASKS = [
    {"intent": "给订单 A1001 退款 50 元", "need": ["refund"]},
    {"intent": "查一下订单 A1001 状态", "need": ["get_order"]},
    {"intent": "取消订单 A1001 的配送", "need": ["cancel"]},
    {"intent": "把配送地址改到新地址", "need": ["address"]},
    {"intent": "给客户发一条发货通知短信", "need": ["notify"]},
    {"intent": "计算退款金额并生成退款单", "need": ["refund"]},
    {"intent": "取消订单并原路退款", "need": ["cancel_refund"]},   # 两种能力都要：单工具无法覆盖
]
KEY = {"refund": "退款", "get_order": "查询订单 状态", "cancel": "取消 订单",
       "address": "地址", "notify": "通知 短信", "cancel_refund": "取消 退款"}

BAD = {
    "do1": {"name": "do1", "desc": "处理数据", "params": "{data: string}", "error": "Error",
            "output_tokens": 2400},
    "do2": {"name": "do2", "desc": "处理请求", "params": "{data: string}", "error": "失败",
            "output_tokens": 2400},
    "do3": {"name": "do3", "desc": "执行操作", "params": "{data: string}", "error": "error occurred",
            "output_tokens": 2400},
    "do4": {"name": "do4", "desc": "业务处理", "params": "{data: string}", "error": "异常",
            "output_tokens": 2400},
    "do5": {"name": "do5", "desc": "通用接口", "params": "{data: string}", "error": "Error",
            "output_tokens": 2400},
    "do6": {"name": "do6", "desc": "系统操作", "params": "{data: string}", "error": "失败",
            "output_tokens": 2400},
}
GOOD = {
    "refund": {"name": "create_refund", "desc": "对已支付订单发起退款；仅在用户明确要求退款时调用",
               "params": "{order_id: string, amount_yuan: int, reason: enum}", "error": "REFUND_EXCEEDS_PAID: 金额超上限，请≤已付金额",
               "output_tokens": 80},
    "get_order": {"name": "get_order", "desc": "按订单号查询订单当前状态与金额；只读",
                  "params": "{order_id: string}", "error": "ORDER_NOT_FOUND: 请向用户核对订单号", "output_tokens": 90},
    "cancel": {"name": "cancel_delivery", "desc": "取消尚未签收订单的配送；已签收时不可用",
               "params": "{order_id: string, reason: string}", "error": "ALREADY_DELIVERED: 已签收不能取消，改走退货",
               "output_tokens": 70},
    "address": {"name": "update_address", "desc": "修改订单收货地址；需提供完整新地址",
                "params": "{order_id: string, address: string}", "error": "ADDRESS_INVALID: 缺省市或街道，请补全",
                "output_tokens": 60},
    "notify": {"name": "send_notification", "desc": "给订单联系人发短信通知；可选模板",
               "params": "{order_id: string, template: enum[shipped,delivered,delay]}", "error": "NO_CONSENT: 未授权触达，需先征得同意",
               "output_tokens": 60},
}


def choose(suite, task, rng):
    """模拟模型按 name+desc 做匹配：命中关键词得分；坏套件描述全是废话→只能瞎猜。"""
    best, best_score = None, -1
    for key, t in suite.items():
        text = t["name"] + " " + t["desc"]
        score = sum(1 for kw in KEY[task["need"][0]].split() if kw in text)
        score += rng.choice([0, 1])          # 匹配噪声
        if score > best_score:
            best, best_score = key, score
    return best, best_score


def parse_ok(tool, task):
    """意图与工具语义是否一致（模型自己不会核对，但这决定这次调用有没有用）。"""
    text = tool["desc"] + " " + tool["name"]
    return all(k in text for k in KEY[task["need"][0]].split())


def run(suite, seed=3, good_errors=False):
    rng = random.Random(seed)
    ok = 0
    recovered = 0
    called_wrong = 0
    out_tokens = 0
    for task in TASKS:
        key, score = choose(suite, task, rng)
        t = suite[key]
        out_tokens += t["output_tokens"]
        if parse_ok(t, task):
            ok += 1
            continue
        called_wrong += 1
        # 调用错了：坏错误信息只说 "Error"，好错误信息告诉下一步怎么改
        if good_errors and rng.random() < 0.85:
            recovered += 1
            ok += 1
    return {"acc": ok / len(TASKS), "wrong": called_wrong, "recovered": recovered,
            "out_tokens": out_tokens, "avg_out": out_tokens / len(TASKS)}


if __name__ == "__main__":
    # 反面教材：把好工具改名成 do1..do6、描述换成废话（参数与能力完全一样）
    bad_suite = GOOD
    good = run(GOOD, good_errors=True)
    good_noerr = run(GOOD, good_errors=False)   # 同样选错，但错误信息不可行动 → 救不回
    bad = run(BAD, good_errors=False)

    # 1) 选择准确率：好命名+好描述 >> 无语义命名
    assert good["acc"] >= 0.83, good
    assert bad["acc"] < good["acc"] - 0.4, (bad, good)
    assert bad["wrong"] >= 4

    # 2) 错误可行动：好套件里错选后能靠错误信息救回；没有结构化错误时救不回
    assert good["recovered"] >= 1, good
    assert good["acc"] > good_noerr["acc"]          # 可行动错误带来的一次真实恢复
    assert good_noerr["recovered"] == 0 and bad["recovered"] == 0

    # 3) 输出开销：坏工具每次回 2400 token 的整包 JSON，好工具只回必要字段
    assert good["avg_out"] < 120 and bad["avg_out"] == 2400
    assert bad["out_tokens"] > good["out_tokens"] * 20

    # 4) 参数防呆差异：坏工具只有一个自由字符串 data（模型不知道要传什么），好工具是强类型参数
    assert all(t["params"] == "{data: string}" for t in BAD.values())
    assert all("order_id" in t["params"] for t in GOOD.values())
    assert sum(1 for t in GOOD.values() if "enum" in t["params"] or "int" in t["params"]) >= 2

    print(f"PASS: 好工具 准确率 {good['acc']:.0%} 救回 {good['recovered']} 平均输出 {good['avg_out']:.0f}tok；"
          f"坏工具 准确率 {bad['acc']:.0%} 救回 {bad['recovered']} 平均输出 {bad['avg_out']:.0f}tok")
