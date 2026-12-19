"""
D7 / 01-Function Calling底层 — FC 底层机制演示 + 参数格式错误的工程处理
验证：模型给的不是"函数调用"而是一段 JSON 文本，工程侧必须自己解析、校验、把错误
变成可回喂给模型的结构化提示再重试；坏 JSON 不能崩、数字字符串要能纠偏（01/01、05）。
跑法：python deep-dives/D7-工具与协议生态/code/01_function_calling.py
依赖：仅 Python 标准库
"""
import json
import re

TOOLS = {
    "transfer": {"required": ["amount", "to"],
                 "types": {"amount": int, "to": str, "currency": str},
                 "enum": {"currency": ["CNY", "USD"]},
                 "range": {"amount": (1, 10_000)}},
    "search": {"required": ["query"], "types": {"query": str, "top_k": int}},
}
EXECUTED = []


def parse_call(raw):
    """模型输出 → (name, args, errors)。只认 JSON，绝不用 eval；错误按类别可读。"""
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if fence:
        text = fence.group(1)
    try:
        obj = json.loads(text)
    except json.JSONDecodeError as e:
        return None, None, [f"invalid_json: {e.msg}"]
    name = obj.get("name") or (obj.get("function") or {}).get("name")
    args = obj.get("arguments", obj.get("parameters"))
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except json.JSONDecodeError:
            return name, None, ["invalid_arguments_json"]
    if name not in TOOLS:
        return name, None, [f"unknown_tool: 可选 {sorted(TOOLS)}"]
    spec = TOOLS[name]
    args = dict(args or {})
    errors = [f"missing_arg: {k}" for k in spec["required"] if k not in args]
    for k, typ in spec["types"].items():
        if k in args and not isinstance(args[k], typ):
            # 工程容错：纯数字字符串（模型常把 500 写成 "500"）直接纠偏
            if typ is int and isinstance(args[k], str) and re.fullmatch(r"-?\d+", args[k].strip()):
                args[k] = int(args[k].strip())
            else:
                errors.append(f"wrong_type: {k} 需要 {typ.__name__}")
    for k, allowed in spec.get("enum", {}).items():
        if k in args and args[k] not in allowed:
            errors.append(f"invalid_enum: {k} 只能是 {allowed}，收到 {args[k]!r}")
    for k, (lo, hi) in spec.get("range", {}).items():
        if isinstance(args.get(k), int) and not (lo <= args[k] <= hi):
            errors.append(f"out_of_range: {k} 需在 [{lo},{hi}]，收到 {args[k]}")
    return name, args, errors


def execute(name, args, model_convo):
    """成功才执行；失败把结构化错误作为工具消息回喂，最多重试 2 轮。"""
    attempts = 0
    while attempts < 3:
        attempts += 1
        n, a, errs = parse_call(model_convo["next"]())
        if not errs:
            EXECUTED.append((n, a))
            return {"ok": True, "attempts": attempts, "call": (n, a)}
        model_convo["feedback"].append({"role": "tool", "error_class": errs[0].split(":")[0], "hint": errs})
    return {"ok": False, "attempts": attempts, "errors": errs}


if __name__ == "__main__":
    # 1) 正常路径：纯 JSON 调用一次通过
    direct = {"next": lambda: json.dumps({"name": "search", "arguments": {"query": "退款政策", "top_k": 3}}),
              "feedback": []}
    r = execute("search", None, direct)
    assert r["ok"] and r["attempts"] == 1 and EXECUTED[-1] == ("search", {"query": "退款政策", "top_k": 3})

    # 2) 坏 JSON：不崩溃，回喂 invalid_json，模型第二次修好（带代码围栏的 JSON 也能解析）
    replies = iter(['{"name": "transfer", "arguments": {"amount": 500, "to": "B",',
                    '```json\n{"name":"transfer","arguments":{"amount":500,"to":"B"}}\n```'])
    conv = {"next": lambda: next(replies), "feedback": []}
    r2 = execute("transfer", None, conv)
    assert r2["ok"] and r2["attempts"] == 2
    assert conv["feedback"][0]["error_class"] == "invalid_json"

    # 3) 类型纠偏：数字字符串 "800" 被转成 int 并进入范围校验
    call = json.dumps({"name": "transfer", "arguments": {"amount": "800", "to": "B", "currency": "CNY"}})
    n, a, errs = parse_call(call)
    assert errs == [] and a["amount"] == 800 and isinstance(a["amount"], int)
    assert isinstance(a["amount"], str) is False

    # 4) 枚举 / 范围 / 缺参：三种错误都带"允许值"，便于模型自我修正
    _, _, e_enum = parse_call(json.dumps({"name": "transfer", "arguments": {"amount": 5, "to": "B", "currency": "RMB"}}))
    assert any("invalid_enum" in e and "CNY" in e for e in e_enum)
    _, _, e_range = parse_call(json.dumps({"name": "transfer", "arguments": {"amount": 0, "to": "B"}}))
    assert any("out_of_range" in e and "10000" in e for e in e_range)
    _, _, e_miss = parse_call(json.dumps({"name": "transfer", "arguments": {"amount": 5}}))
    assert any("missing_arg: to" in e for e in e_miss)
    _, _, e_tool = parse_call(json.dumps({"name": "delete_all", "arguments": {}}))
    assert any("unknown_tool" in e and "transfer" in e for e in e_tool)

    # 5) 失败重试上限：连续 3 次坏输出 → 返回失败但不抛异常，不执行任何副作用
    before = len(EXECUTED)
    bad = {"next": lambda: "{not json at all", "feedback": []}
    r5 = execute("transfer", None, bad)
    assert r5["ok"] is False and r5["attempts"] == 3 and len(EXECUTED) == before
    assert len(bad["feedback"]) == 3 and {f["error_class"] for f in bad["feedback"]} == {"invalid_json"}

    # 6) 可修正错误：第 1 次缺 currency 枚举错、第 2 次改正 → 总尝试 2 次
    fix_replies = iter([json.dumps({"name": "transfer", "arguments": {"amount": 5, "to": "B", "currency": "RMB"}}),
                        json.dumps({"name": "transfer", "arguments": {"amount": 5, "to": "B", "currency": "CNY"}})])
    conv2 = {"next": lambda: next(fix_replies), "feedback": []}
    r6 = execute("transfer", None, conv2)
    assert r6["ok"] and r6["attempts"] == 2 and r6["call"][1]["currency"] == "CNY"

    print(f"PASS: 6 组用例通过；执行 {len(EXECUTED)} 次；错误分类覆盖 json/type/enum/range/missing/unknown")
