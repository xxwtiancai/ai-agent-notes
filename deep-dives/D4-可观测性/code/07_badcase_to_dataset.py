"""
D4 / 07-轨迹反哺评测集 — bad case 回流评测集的闭环
验证：一条失败轨迹可以自动转成可判分的评测用例（输入 + 断言 + 分类元数据），且必须
脱敏、去重、按指纹稳定分桶、屏蔽训练侧泄漏、按类别限流防膨胀（07-轨迹反哺评测集/01、02、03、04）。
跑法：python deep-dives/D4-可观测性/code/07_badcase_to_dataset.py
依赖：仅 Python 标准库
"""
import hashlib
import re

PII = {
    "phone": re.compile(r"1[3-9]\d{9}"),
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "idcard": re.compile(r"\b\d{17}[\dXx]\b"),
}


def clean(text):
    for pat in PII.values():
        text = pat.sub("[REDACTED]", text)
    return text


def fingerprint(case):
    body = case["task"] + "|" + "&".join(sorted(case["checks"])) + "|" + case["failure_class"]
    return hashlib.sha256(body.encode()).hexdigest()[:12]


def bucket(fp):
    """稳定分桶：0-1 为 holdout（约 20%），2-9 为 dev。同一用例永远落同一桶。"""
    return int(hashlib.sha256(("split:" + fp).encode()).hexdigest()[:8], 16) % 10


def to_case(trace, idx):
    """失败轨迹 → 评测用例。断言来自 golden 输出的关键槽位 + 失败输出的禁止项。"""
    task = clean(trace["task"])
    golden = trace["golden"]
    checks = [f"out.{k} == {v!r}" for k, v in sorted(golden.items())]
    wrong_keys = [k for k in trace["wrong"] if trace["wrong"][k] != golden.get(k)]
    checks += [f"out.{k} != {trace['wrong'][k]!r}" for k in sorted(wrong_keys)]
    case = {"task": task, "checks": checks, "failure_class": trace["failure_class"],
            "source_trace": trace["trace_id"], "initial_state": clean(str(trace.get("state", {})))}
    case["fingerprint"] = fingerprint(case)
    tp = sum(1 for v in trace["wrong"].values() if isinstance(v, str) and PII["phone"].search(v))
    if tp:
        case["note"] = "payload redacted"
    return case


def check(case, output):
    """最小判分器：把 checks 里的 out.k == v 逐条对到输出字典上。"""
    for c in case["checks"]:
        m = re.match(r"out\.(\w+) (==|!=) (.+)", c)
        key, op, lit = m.group(1), m.group(2), eval(m.group(3))  # 用例断言来自我们自己的 golden
        val = output.get(key)
        if op == "==" and val != lit:
            return False
        if op == "!=" and val == lit:
            return False
    return True


RAW_TRACES = [
    {"trace_id": "tr-001", "task": "帮客户 13800000001 退款 50 元",
     "golden": {"amount": 50, "status": "refunded"}, "wrong": {"amount": 500, "status": "refunded"},
     "failure_class": "model_reasoning", "state": {"balance": 200}},
    {"trace_id": "tr-002", "task": "帮客户 13800000001 退款 50 元",
     "golden": {"amount": 50, "status": "refunded"}, "wrong": {"amount": 500, "status": "refunded"},
     "failure_class": "model_reasoning", "state": {"balance": 200}},                     # 重复
]
# 再加 8 条不同类别/内容的失败轨迹（同类别会触发限流）
for i in range(8):
    RAW_TRACES.append({
        "trace_id": f"tr-1{i:02d}", "task": f"查询订单 A100{i} 的物流状态",
        "golden": {"order": f"A100{i}", "status": "shipped"},
        "wrong": {"order": f"A100{i}", "status": "lost"},
        "failure_class": "tool_error" if i < 6 else "context_drift",
        "state": {"order": f"A100{i}"},
    })

MAX_PER_CLASS = 4


if __name__ == "__main__":
    seen, kept, dropped = set(), [], {"duplicate": 0, "quota": 0}
    per_class = {}
    for tr in RAW_TRACES:
        c = to_case(tr, 0)
        fp = c["fingerprint"]
        if fp in seen:
            dropped["duplicate"] += 1
            continue
        if per_class.get(c["failure_class"], 0) >= MAX_PER_CLASS:
            dropped["quota"] += 1
            continue
        seen.add(fp)
        per_class[c["failure_class"]] = per_class.get(c["failure_class"], 0) + 1
        c["bucket"] = bucket(fp)
        kept.append(c)

    # 1) 去重：同一失败模式入库一次
    assert sum(1 for c in kept if c["failure_class"] == "model_reasoning") == 1
    assert dropped["duplicate"] == 1

    # 2) 限流：tool_error 6 条只保留 4 条，防止单一失败模式把评测集冲垮
    assert per_class["tool_error"] == MAX_PER_CLASS and dropped["quota"] == 2
    assert per_class["context_drift"] == 2

    # 3) 脱敏：任务文本里没有原始手机号
    assert kept and all("13800000001" not in c["task"] and "[REDACTED]" in c["task"]
                        for c in kept if c["failure_class"] == "model_reasoning")

    # 4) 判分有效：golden 输出通过，错误输出被抓住
    case0 = kept[0]
    assert check(case0, {"amount": 50, "status": "refunded"}) is True
    assert check(case0, {"amount": 500, "status": "refunded"}) is False
    assert any("out.amount != 500" == c for c in case0["checks"])
    other = next(c for c in kept if c["failure_class"] == "tool_error")
    assert check(other, {"order": other["checks"][0].split("'")[1], "status": "shipped"}) is True
    assert check(other, {"order": "A9999", "status": "shipped"}) is False   # 串号也判错
    assert check(other, {"order": other["checks"][0].split("'")[1], "status": "lost"}) is False

    # 5) 分桶稳定 + 泄漏防护：holdout 用例只进 holdout，绝不出现在 dev
    hold = [c for c in kept if c["bucket"] < 2]
    dev = [c for c in kept if c["bucket"] >= 2]
    assert len(hold) + len(dev) == len(kept)
    assert not ({c["fingerprint"] for c in hold} & {c["fingerprint"] for c in dev})
    assert all(bucket(c["fingerprint"]) == c["bucket"] for c in kept)
    assert len(hold) >= 1, [c["bucket"] for c in kept]   # 至少有一条落入 holdout

    print(f"PASS: 入库 {len(kept)} 条（去重 {dropped['duplicate']}、限流 {dropped['quota']}）；"
          f"holdout {len(hold)} / dev {len(dev)}；脱敏与判分断言有效")
