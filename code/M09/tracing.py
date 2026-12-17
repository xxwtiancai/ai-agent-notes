"""
M09 / 04 — 可观测性最小实现：trace / span / event + 成本归因
验证：三层模型（trace/span/event）+ 全量留存 + 成本按任务/用户归因
跑法：python code/M09/tracing.py
依赖：标准库
"""
from __future__ import annotations
import time


class Tracer:
    def __init__(self):
        self.traces: dict[str, dict] = {}

    def new_trace(self, trace_id: str, task: str, user: str):
        self.traces[trace_id] = {"task": task, "user": user, "spans": [], "events": [], "cost": 0.0}

    def span(self, trace_id: str, name: str, fn):
        t0 = time.time()
        out = fn()
        dt = time.time() - t0
        self.traces[trace_id]["spans"].append({"name": name, "ms": round(dt * 1000, 2)})
        return out

    def event(self, trace_id: str, kind: str, payload: dict):
        self.traces[trace_id]["events"].append({"kind": kind, "payload": payload})

    def add_cost(self, trace_id: str, cost: float):
        self.traces[trace_id]["cost"] += cost

    def by(self, key: str) -> dict:
        out = {}
        for t in self.traces.values():
            out[t[key]] = round(out.get(t[key], 0.0) + t["cost"], 4)
        return out


if __name__ == "__main__":
    tr = Tracer()
    tr.new_trace("t1", task="查天气", user="u1")
    tr.span("t1", "llm_call", lambda: "决定调 weather")
    tr.event("t1", "tool_call", {"tool": "weather", "args": {"city": "北京"}})
    tr.span("t1", "tool_call:weather", lambda: "北京晴")
    tr.add_cost("t1", 0.02)

    tr.new_trace("t2", task="查天气", user="u2")
    tr.add_cost("t2", 0.03)

    print("trace 数量:", len(tr.traces))
    print("t1 spans:", tr.traces["t1"]["spans"])
    print("t1 events:", tr.traces["t1"]["events"])
    print("按任务归因:", tr.by("task"))
    print("按用户归因:", tr.by("user"))
    assert len(tr.traces["t1"]["spans"]) == 2 and tr.by("task")["查天气"] > 0
    print("自测通过：三层模型 + 全量留存 + 成本归因")
