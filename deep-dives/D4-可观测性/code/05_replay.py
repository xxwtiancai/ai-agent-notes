"""
D4 / 05-回放与复现 — 轨迹回放与决策链重放
验证：回放有两种——结果回放（按记录的工具输出重跑流程，确定、可复现状态）与决策链重放
（把同样的输入再喂给模型，可能分叉）；外部副作用绝不能真的再执行一次（05-回放与复现/01、02、03）。
跑法：python deep-dives/D4-可观测性/code/05_replay.py
依赖：仅 Python 标准库
"""
import copy
import random

LOG = [
    {"seq": 0, "type": "user", "text": "从 A 账户转 50 元给 B"},
    {"seq": 1, "type": "llm", "decision": {"tool": "get_balance", "account": "A"}, "prompt_tokens": 900},
    {"seq": 2, "type": "tool", "tool": "get_balance", "output": {"balance": 200}, "latency_ms": 120},
    {"seq": 3, "type": "llm", "decision": {"tool": "transfer", "amount": 50}, "prompt_tokens": 1100},
    {"seq": 4, "type": "tool", "tool": "transfer", "output": {"ok": True, "tx": "tx-1"}, "latency_ms": 300},
    {"seq": 5, "type": "llm", "decision": {"final": "已转 50 元"}, "prompt_tokens": 1250},
]


def model_step(seq, state, rng=None, perturb=False):
    """确定性模型：决策只依赖当前 state。perturb=True 时在阈值附近抖动，模拟随机性。"""
    if seq == 1:
        return {"tool": "get_balance", "account": "A"}
    if seq == 3:
        amount = state.get("amount", 50)
        balance = state["balance"]
        if perturb and rng is not None:
            balance += rng.choice([-60, 0, 60])
        if balance >= amount:
            return {"tool": "transfer", "amount": amount}
        return {"final": "余额不足，未执行"}
    if seq == 5:
        if state.get("transferred"):
            return {"final": "已转 50 元"}
        return {"final": "余额不足，未执行"}
    return None


class ToolBox:
    """工具层：live=True 才产生真实副作用；回放只用记录值。"""

    def __init__(self, recorded=None, live=True):
        self.recorded = recorded or {}
        self.live = live
        self.side_effects = 0
        self.calls = []

    def call(self, tool, args, seq):
        self.calls.append((seq, tool))
        if not self.live:
            return self.recorded.get(seq, {}).get("output")
        if tool == "get_balance":
            return {"balance": 200}
        if tool == "transfer":
            self.side_effects += 1
            return {"ok": True, "tx": "tx-1"}
        raise ValueError(tool)


def run_live():
    tb, state, log = ToolBox(live=True), {"amount": 50}, [{"seq": 0, "type": "user", "text": "从 A 账户转 50 元给 B"}]
    dec = model_step(1, state)
    log.append({"seq": 1, "type": "llm", "decision": dec})
    out = tb.call("get_balance", {}, 2)
    state["balance"] = out["balance"]
    log.append({"seq": 2, "type": "tool", "tool": "get_balance", "output": out})
    dec = model_step(3, state)
    log.append({"seq": 3, "type": "llm", "decision": dec})
    out = tb.call(dec["tool"], dec, 4)
    state["transferred"] = out["ok"]
    log.append({"seq": 4, "type": "tool", "tool": "transfer", "output": out})
    dec = model_step(5, state)
    log.append({"seq": 5, "type": "llm", "decision": dec})
    state["final"] = dec["final"]
    return log, state, tb


def replay_result(log, overrides=None):
    """结果回放：决策照抄日志，工具输出用日志记录值（可被 overrides 改）。零副作用。"""
    recorded = {e["seq"]: e for e in log if e["type"] == "tool"}
    recorded.update(overrides or {})
    tb = ToolBox(recorded=recorded, live=False)
    state = {"amount": 50, "balance": None, "transferred": False, "final": None}
    for e in log:
        if e["type"] == "user":
            continue
        if e["type"] == "llm":
            # 决策照抄；带 tool 的决策只是提议，真正的结果由下一条 tool 事件给出
            if "final" in e["decision"]:
                state["final"] = e["decision"]["final"]
            continue
        out = tb.call(e["tool"], {}, e["seq"])
        if e["tool"] == "get_balance":
            state["balance"] = out["balance"]
        else:
            state["transferred"] = out["ok"]
    return state, tb


def replay_decision(log, rng=None, perturb=False):
    """决策链重放：对每个 llm 事件重新调用模型，返回 (新决策序列, 首个分叉 seq)。"""
    state, new_decs, first_div = {"amount": 50, "balance": None, "transferred": False}, [], None
    for e in log:
        if e["type"] == "user":
            continue
        if e["type"] == "tool":
            if e["tool"] == "get_balance":
                state["balance"] = e["output"]["balance"]
            else:
                state["transferred"] = e["output"]["ok"]
            continue
        nd = model_step(e["seq"], state, rng=rng, perturb=perturb)
        new_decs.append(nd)
        if nd != e["decision"] and first_div is None:
            first_div = e["seq"]
        if "tool" in nd:
            if nd["tool"] == "get_balance":
                state["balance"] = 200
            else:
                state["transferred"] = True
        else:
            state["final"] = nd["final"]
    return new_decs, first_div


if __name__ == "__main__":
    log, live_state, tb = run_live()
    assert tb.side_effects == 1                     # 真实运行恰好转了一次账

    # 1) 结果回放：确定复现同一终态，且不产生任何副作用
    state, replay_tb = replay_result(log)
    assert state == live_state
    assert replay_tb.side_effects == 0 and replay_tb.calls == [(2, "get_balance"), (4, "transfer")]
    assert replay_result(copy.deepcopy(log))[0] == live_state   # 幂等

    # 2) 反事实回放：把余额改小 → 决策照抄日志导致终态变成"已转 50"（结果回放不校验决策对错）
    counter, _ = replay_result(log, overrides={2: {"output": {"balance": 10}}})
    assert counter["transferred"] is True

    # 3) 决策链重放：同一模型重放 → 无分叉；同模型看新余额 → 在第 3 步分叉
    same, div1 = replay_decision(log, rng=random.Random(1), perturb=True)
    assert div1 is None                             # 余额 200，随机性不影响"够不够"的判定
    # 用反事实输入重放：state 的余额 10 → 模型拒绝（需要让日志携带新余额）
    forged = copy.deepcopy(log)
    forged[2]["output"]["balance"] = 10
    # replay_decision 会把 balance 读到 state；注意 seq=3 时 state["balance"] 来自日志
    nd, div2 = replay_decision(forged, rng=random.Random(1))
    assert div2 == 3 and nd[1] == {"final": "余额不足，未执行"}
    assert len(nd) == 3

    # 4) 随机性：阈值边界上抖动的模型重放会出现分叉，且能定位首次分叉点
    boundary = copy.deepcopy(log)
    boundary[2]["output"]["balance"] = 50            # 正好等于转账额
    divs = {replay_decision(boundary, rng=random.Random(s), perturb=True)[1] for s in range(20)}
    assert divs <= {None, 3, 5} and None in divs   # 同一轨迹多次重放：有的稳、有的在第 3 步就分叉
    assert 3 in divs                                # 边界样本必然出现"模型重放结果不同"

    print(f"PASS: 结果回放复现终态且零副作用；反事实余额 10 时结果回放仍'已转'→需决策链重放分叉于 seq={div2}")
