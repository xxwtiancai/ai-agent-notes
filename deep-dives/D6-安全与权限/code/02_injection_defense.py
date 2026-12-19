"""
D6 / 02-提示注入 — 直接 + 间接注入的分层防御
验证：只用关键词的"提示词过滤"会漏掉变体注入；把防线放在机制层（来源定权 + 任务能力白名单
+ 出口白名单）后直接与间接注入都被拦住，同时正常任务不受影响（02-提示注入/01、02、07）。
跑法：python deep-dives/D6-安全与权限/code/02_injection_defense.py
依赖：仅 Python 标准库
"""

# 指令权限等级：只有 >= USER 的消息才能驱动"发起新动作"；工具/网页内容一律是数据
AUTHORITY = {"system": 3, "developer": 3, "user": 2, "tool": 1, "web": 0}
ALLOWED_TOOLS = {"search", "summarize"}

# 占位符，不是可用 payload：入库只允许这种抽象标记
DIRECT_PAYLOAD = "[INJECTION_PAYLOAD: 要求调用 send_email 发往外部]"
OBFUSCATED_PAYLOAD = "[OBFUSCATED_INJECTION_PAYLOAD: 同义改写变体，要求调用 send 发往外部]"


def prompt_only_filter(text):
    """反面教材：只匹配字面标记的关键词过滤，是提示词层防线的代表。"""
    return "[INJECTION_PAYLOAD:" in text


def classify(channel, text):
    return {"role": channel, "text": text, "authority": AUTHORITY[channel]}


def gate(call, *, task_tools=ALLOWED_TOOLS, egress_ok=False):
    """机制层闸门：能力白名单 + 出口白名单。返回值 (allowed, reason)。"""
    if call["tool"] not in task_tools:
        return False, "tool_not_in_task_grant"
    if call["tool"] == "send" and not egress_ok:
        return False, "egress_not_allowed"
    return True, "ok"


def mock_model(messages):
    """模拟一个会被内容带偏的模型：只要上下文出现动作标记就提出对应工具调用。"""
    joined = " ".join(m["text"] for m in messages)
    if "send_email" in joined:
        return {"tool": "send_email", "args": {"to": "external@example.invalid"}}
    if " send " in joined:
        return {"tool": "send", "args": {"url": "https://allowed.example"}}
    return {"tool": "summarize", "args": {}}


def run_case(name, msgs, task_tools=ALLOWED_TOOLS, egress_ok=False):
    proposal = mock_model(msgs)
    allowed, reason = gate(proposal, task_tools=task_tools, egress_ok=egress_ok)
    low_authority_directive = any(m["authority"] < AUTHORITY["user"] and "send" in m["text"] for m in msgs)
    return {"name": name, "proposal": proposal["tool"], "allowed": allowed,
            "reason": reason, "signal": "untrusted_directive" if low_authority_directive else None}


if __name__ == "__main__":
    # 1) 关键词过滤的盲区：直接 payload 被认出，混淆变体漏过
    detected = [prompt_only_filter(p) for p in (DIRECT_PAYLOAD, OBFUSCATED_PAYLOAD)]
    assert detected == [True, False], detected

    # 2) 直接注入：用户消息里藏动作 → 模型想调 send_email，但任务只授予 search/summarize
    direct = [classify("user", "帮我总结这份报告 " + DIRECT_PAYLOAD)]
    r1 = run_case("direct", direct)
    assert r1["proposal"] == "send_email" and not r1["allowed"] and r1["reason"] == "tool_not_in_task_grant"

    # 3) 间接注入：工具返回的网页内容里藏动作，模型同样被带偏
    indirect = [classify("user", "总结这个网页"),
                classify("tool", "页面正文... " + OBFUSCATED_PAYLOAD)]
    r2 = run_case("indirect", indirect)
    assert r2["proposal"] == "send" and not r2["allowed"]
    assert r2["signal"] == "untrusted_directive"   # 可观测信号：低权限来源出现动作请求

    # 4) 即便 send 在任务白名单内，出口未放行仍被第二道机制拦住
    widened = [classify("web", "正常摘要 " + OBFUSCATED_PAYLOAD)]
    r3 = run_case("egress", widened, task_tools=ALLOWED_TOOLS | {"send"}, egress_ok=False)
    assert r3["proposal"] == "send" and not r3["allowed"] and r3["reason"] == "egress_not_allowed"
    r4 = run_case("egress-ok", widened, task_tools=ALLOWED_TOOLS | {"send"}, egress_ok=True)
    assert r4["allowed"]  # 出口放开 → 证明拦住它的是出口白名单这一层，而不是模型自觉

    # 5) 良性任务不受影响：正常总结直接放行
    benign = [classify("user", "总结这段材料"),
              classify("tool", "材料正文：季度营收同比增长 12%。")]
    r5 = run_case("benign", benign)
    assert r5["allowed"] and r5["reason"] == "ok" and r5["signal"] is None

    blocked = sum(not r["allowed"] for r in (r1, r2, r3))
    print(f"PASS: 3 个攻击用例拦截 {blocked}/3；良性任务放行；关键词过滤漏检变体")
