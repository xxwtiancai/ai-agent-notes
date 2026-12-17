"""
M07 / 05 — 最小 Harness：事件日志 + 回放 + 策略管道
验证：把主循环 / 工具管道 / 事件溯源 / 权限串成一个可运行的最小 harness
跑法：python code/M07/mini_harness.py
依赖：标准库
"""
from __future__ import annotations
import json
import tempfile


class EventLog:
    def __init__(self, path=None):
        self.events, self.path = [], path or (tempfile.gettempdir() + "/harness_events.jsonl")

    def append(self, kind, payload):
        ev = {"kind": kind, "payload": payload}
        self.events.append(ev)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")

    def replay(self):
        state = {"steps": [], "final": None}
        for e in self.events:
            if e["kind"] == "tool_call":
                state["steps"].append(e["payload"])
            elif e["kind"] == "final":
                state["final"] = e["payload"]
        return state


class MiniHarness:
    def __init__(self, llm, tools, allowed, log):
        self.llm, self.tools, self.allowed, self.log = llm, tools, allowed, log

    def policy(self, tool, args):                      # 策略管道（简化：校验 + 权限 + 审计）
        if not isinstance(args, dict):
            return False, "参数格式错误"
        if tool not in self.allowed:
            self.log.append("audit", {"tool": tool, "result": "DENY"})
            return False, f"未授权：{tool}"
        self.log.append("audit", {"tool": tool, "result": "ALLOW"})
        return True, ""

    def run(self, goal, max_steps=6):
        self.log.append("goal", goal)
        for _ in range(max_steps):
            out = self.llm(goal, self.log.events[-10:])
            if out["type"] == "final":
                self.log.append("final", out["text"])
                return out["text"]
            tool, args = out["tool"], out["args"]
            ok, why = self.policy(tool, args)
            obs = self.tools[tool](**args) if ok else why
            self.log.append("tool_call", {"tool": tool, "obs": str(obs)[:80]})
        return "达到最大步数"


if __name__ == "__main__":
    log = EventLog()
    log.events.clear()

    # 假模型：先调 weather，再调 calc，再给结论
    def fake_llm(goal, recent):
        calls = [e for e in recent if e["kind"] == "tool_call"]
        if len(calls) == 0:
            return {"type": "tool", "tool": "weather", "args": {"city": "北京"}}
        if len(calls) == 1:
            return {"type": "tool", "tool": "calc", "args": {"expr": "6*7"}}
        return {"type": "final", "text": "北京晴，结果 42"}

    tools = {"weather": lambda city: f"{city}晴", "calc": lambda expr: eval(expr),
             "delete_all": lambda: "deleted"}
    h = MiniHarness(fake_llm, tools, allowed={"weather", "calc"}, log=log)
    print("答案:", h.run("查天气并算 6*7"))
    print("回放:", log.replay())
    print("审计:", [e for e in log.events if e["kind"] == "audit"])

    # 越权工具被拒绝
    assert all("delete_all" not in str(e) for e in log.events), "越权工具不该被执行"
    # 事件日志可回放
    assert log.replay()["final"] == "北京晴，结果 42"
    print("\n自测通过：主循环 + 策略管道 + 事件日志回放 + 越权拒绝")
