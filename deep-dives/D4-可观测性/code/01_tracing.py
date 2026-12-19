"""
D4 / 01-Event-Span-Trace模型 — event / span / trace 三层最小实现
验证：三层各司其职——trace 是一次任务的因果全集，span 是有起止/父子关系的阶段，
event 是 span 内的瞬时点；用 context manager 自动挂父子，export 出来是平铺 JSONL
（02-为什么三层都要有；01-与OpenTelemetry语义约定的对齐）。
跑法：python deep-dives/D4-可观测性/code/01_tracing.py
依赖：仅 Python 标准库
"""
import contextlib
import json
import time
import uuid


class Tracer:
    def __init__(self, name):
        self.trace_id = uuid.uuid4().hex[:16]
        self.name = name
        self.spans = []
        self.events = []
        self._stack = []
        self._t0 = time.perf_counter()

    @contextlib.contextmanager
    def span(self, name, kind="internal", **attrs):
        parent = self._stack[-1] if self._stack else None
        s = {"trace_id": self.trace_id, "span_id": uuid.uuid4().hex[:8],
             "parent_id": parent["span_id"] if parent else None,
             "name": name, "kind": kind, "attrs": attrs,
             "start_ms": round((time.perf_counter() - self._t0) * 1000, 3),
             "status": "ok", "end_ms": None, "duration_ms": None}
        self.spans.append(s)
        self._stack.append(s)
        try:
            yield s
        except Exception as e:
            s["status"] = "error"
            s["attrs"]["error"] = type(e).__name__
            raise
        finally:
            self._stack.pop()
            s["end_ms"] = round((time.perf_counter() - self._t0) * 1000, 3)
            s["duration_ms"] = round(s["end_ms"] - s["start_ms"], 3)

    def event(self, name, **attrs):
        """瞬时点：挂在当前 span 上；没有当前 span 则挂 trace 根。"""
        cur = self._stack[-1]["span_id"] if self._stack else None
        e = {"trace_id": self.trace_id, "span_id": cur, "name": name, "attrs": attrs,
             "ts_ms": round((time.perf_counter() - self._t0) * 1000, 3)}
        self.events.append(e)
        return e

    def export(self):
        """平铺导出：span 与 event 各占一行 JSONL，靠 trace_id/span_id 关联。"""
        rows = [dict(sp, record="span") for sp in self.spans]
        rows += [dict(ev, record="event") for ev in self.events]
        return "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in rows)

    def tree(self):
        """按 parent_id 重建树，用来人读/排障。"""
        kids = {}
        for s in self.spans:
            kids.setdefault(s["parent_id"], []).append(s)
        lines = []

        def walk(pid, depth):
            for s in kids.get(pid, []):
                lines.append("  " * depth + f"{s['name']} [{s['kind']}] {s['duration_ms']}ms {s['status']}")
                walk(s["span_id"], depth + 1)

        walk(None, 0)
        return "\n".join(lines)


def fake_agent(tracer: Tracer):
    with tracer.span("agent.run", kind="agent", model="big") as root:
        with tracer.span("llm.plan", kind="llm", step=1) as plan:
            tracer.event("token.usage", prompt=1200, completion=180)
            tracer.event("cache.miss")
        with tracer.span("tool.search", kind="tool", step=1) as tool:
            tracer.event("retry", attempt=1)
            tracer.event("retry", attempt=2)
        with tracer.span("llm.answer", kind="llm", step=2) as ans:
            tracer.event("token.usage", prompt=2400, completion=420)
        try:
            with tracer.span("tool.pay", kind="tool", step=2):
                tracer.event("permission.denied", scope="pay:write")
                raise PermissionError("denied")
        except PermissionError:
            pass
        return len(tracer.spans)


if __name__ == "__main__":
    t = Tracer("demo-task")
    n = fake_agent(t)
    assert n == 5
    assert len(t.events) == 6

    # 1) 三层关系：1 个根 span，其余父节点都存在且指向更早出现的 span
    by_id = {s["span_id"]: s for s in t.spans}
    roots = [s for s in t.spans if s["parent_id"] is None]
    assert len(roots) == 1 and roots[0]["name"] == "agent.run"
    for s in t.spans:
        if s["parent_id"] is not None:
            assert s["parent_id"] in by_id
        assert s["trace_id"] == t.trace_id

    # 2) 父子挂对：llm.plan / tool.search 挂根，retry 事件挂到 tool.search
    search = next(s for s in t.spans if s["name"] == "tool.search")
    retries = [e for e in t.events if e["name"] == "retry"]
    assert all(e["span_id"] == search["span_id"] for e in retries)
    assert search["parent_id"] == roots[0]["span_id"]

    # 3) 起止与耗时：父 span 包住子 span，耗时 = end - start
    root = roots[0]
    for s in t.spans:
        assert s["end_ms"] is not None and s["duration_ms"] >= 0
        assert root["start_ms"] <= s["start_ms"] and s["end_ms"] <= root["end_ms"] + 1e-6
        assert abs(s["duration_ms"] - (s["end_ms"] - s["start_ms"])) < 1e-6

    # 4) 异常不改控制流但标记状态，且 span 仍被正确关闭
    pay = next(s for s in t.spans if s["name"] == "tool.pay")
    assert pay["status"] == "error" and pay["attrs"]["error"] == "PermissionError"
    assert t._stack == [] and pay["end_ms"] is not None

    # 5) 导出：每行一条 JSON，全带 trace_id；event 可独立查询
    rows = [json.loads(line) for line in t.export().splitlines()]
    assert len(rows) == 5 + 6
    assert all(r["trace_id"] == t.trace_id and r["record"] in ("span", "event") for r in rows)
    assert sum(1 for r in rows if r.get("name") == "token.usage") == 2

    print("PASS: 1 trace / %d spans / %d events；树结构：\n%s" % (len(t.spans), len(t.events), t.tree()))
