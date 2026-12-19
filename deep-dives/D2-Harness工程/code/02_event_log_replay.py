"""
D2 / 04-02-03-04-05 — 事件溯源、replay、resume、分叉
验证：
  1) 追加写事件日志 → 纯函数 fold 得到状态；增量状态 == 从头 replay
  2) 任意前缀可重建；未完成的 tool_call 可 resume（先补 tool_result 再继续）
  3) 从中间分叉出新日志互不影响；乱序/未知事件必须报错而不是静默吞掉
跑法：python deep-dives/D2-Harness工程/code/02_event_log_replay.py
依赖：标准库
"""
import copy


def append(log: list[dict], etype: str, **data) -> dict:
    seq = (log[-1]["seq"] + 1) if log else 1
    ev = {"seq": seq, "type": etype, "data": data}
    log.append(ev)
    return ev


def initial_state() -> dict:
    return {"messages": [], "steps": 0, "pending": None, "status": "running"}


def apply(state: dict, ev: dict) -> dict:
    """纯 reducer：返回新状态，不改入参；非法事件抛 ValueError。"""
    s = copy.deepcopy(state)
    t, d = ev["type"], ev["data"]
    if t == "user":
        s["messages"].append({"role": "user", "content": d["content"]})
    elif t == "model":
        s["messages"].append({"role": "assistant", "text": d.get("text", "")})
        tc = d.get("tool_call")
        s["pending"] = dict(tc) if tc else None
    elif t == "tool_result":
        if not s["pending"] or s["pending"]["id"] != d["id"]:
            raise ValueError(f"孤儿或错配的 tool_result: {d['id']}")
        s["messages"].append({"role": "tool", "tool_call_id": d["id"], "content": d["content"]})
        s["pending"] = None
        s["steps"] += 1
    elif t == "finish":
        s["messages"].append({"role": "assistant", "text": d["answer"]})
        s["status"] = "done"
    else:
        raise ValueError(f"unknown event: {t}")
    return s


def rebuild(log: list[dict], upto: int | None = None) -> dict:
    """replay：只依赖事件前缀，得到任意时刻的状态。"""
    s = initial_state()
    for ev in (log if upto is None else log[:upto]):
        s = apply(s, ev)
    return s


def live_state(log: list[dict]) -> dict:
    """模拟在线路径：逐条 apply 而不是重放（应与 rebuild 完全一致）。"""
    s = initial_state()
    for ev in log:
        s = apply(s, ev)
    return s


def fork(log: list[dict], at: int) -> list[dict]:
    """从第 at 条事件之后分叉：新日志只含前缀（seq 连续），后续各写各的。"""
    return copy.deepcopy(log[:at])


if __name__ == "__main__":
    log: list[dict] = []
    append(log, "user", content="帮我查北京天气并给出穿衣建议")
    append(log, "model", text="先查天气", tool_call={"id": "t1", "name": "get_weather", "args": {"city": "北京"}})
    append(log, "tool_result", id="t1", content="晴，25℃")
    append(log, "model", text="根据天气给建议")
    append(log, "finish", answer="建议穿短袖。")

    live = live_state(log)
    assert live == rebuild(log)
    assert live["status"] == "done" and live["steps"] == 1 and len(live["messages"]) == 5
    assert [e["seq"] for e in log] == [1, 2, 3, 4, 5]

    # 任意前缀 replay
    s2 = rebuild(log, upto=2)
    assert s2["status"] == "running" and s2["pending"]["id"] == "t1" and s2["steps"] == 0

    # resume：日志只到 tool_call 时，补齐结果即可继续（不丢上下文）
    partial = copy.deepcopy(log[:2])
    append(partial, "tool_result", id="t1", content="晴，25℃")
    append(partial, "finish", answer="可以穿短袖")
    assert rebuild(partial)["status"] == "done" and len(rebuild(partial)["messages"]) == 4

    # 分叉：从第 2 条之后分叉，原日志不受影响
    branch = fork(log, 2)
    append(branch, "tool_result", id="t1", content="雨，18℃")
    append(branch, "finish", answer="记得带伞")
    assert rebuild(branch)["messages"][-1]["text"] == "记得带伞"
    assert rebuild(log)["messages"][-1]["text"] == "建议穿短袖。"
    assert [e["seq"] for e in branch] == [1, 2, 3, 4] and log[-1]["seq"] == 5

    # 错误路径：孤儿结果 / 未知事件都不许静默
    errs = 0
    for bad in [{"seq": 99, "type": "tool_result", "data": {"id": "nope", "content": "x"}},
                {"seq": 99, "type": "weird", "data": {}}]:
        try:
            apply(rebuild(log), bad)
        except ValueError:
            errs += 1
    assert errs == 2

    print("事件数:", len(log), "| 状态:", live["status"], "| 步数:", live["steps"])
    print("前缀 replay(pending):", s2["pending"])
    print("分叉分支最后一条:", branch[-1]["data"])
    print("结论：状态可由事件完全重建；resume/分叉/乱序防护自测通过")
