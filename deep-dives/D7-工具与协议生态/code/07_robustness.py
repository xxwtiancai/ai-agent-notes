"""
D7 / 07-工具鲁棒性 — 校验 / 重试 / 超时 / 幂等 / 熔断 / 异常隔离
验证：工具调用层必须自己兜住一切：参数先校验、瞬时错误按退避重试、超时重试靠幂等键
保证副作用只发生一次、连续失败熔断快速失败、任何工具异常都不能拖垮主循环（07/01–06）。
跑法：python deep-dives/D7-工具与协议生态/code/07_robustness.py
依赖：仅 Python 标准库
"""


class ToolError(Exception):
    retryable = False


class Transient(ToolError):
    retryable = True


class UpstreamTimeout(ToolError):
    retryable = True


class Breaker:
    def __init__(self, threshold=3, cooldown=10):
        self.threshold, self.cooldown = threshold, cooldown
        self.fails, self.opened_at, self.state = 0, None, "closed"

    def allow(self, now):
        if self.state == "open" and now - self.opened_at >= self.cooldown:
            self.state = "half_open"
        return self.state in ("closed", "half_open")

    def record(self, ok, now):
        if ok:
            self.fails, self.state = 0, "closed"
        else:
            self.fails += 1
            if self.state == "half_open" or self.fails >= self.threshold:
                self.state, self.opened_at = "open", now


class ToolBox:
    """工具调用层：校验 + 幂等 + 重试 + 超时 + 熔断 + 异常隔离。"""

    REQUIRED = {"transfer": ["amount", "to"], "search": ["query"]}

    def __init__(self, timeout=5, retries=2, breaker=None):
        self.timeout, self.retries = timeout, retries
        self.breaker = breaker or Breaker()
        self.clock = 0
        self.idem_seen = {}     # 幂等键 -> 已成功的结果
        self.side_effects = 0
        self.calls = []

    def validate(self, tool, args):
        if tool not in self.REQUIRED:
            return "unknown_tool"
        for k in self.REQUIRED[tool]:
            if k not in args:
                return f"missing:{k}"
        if tool == "transfer" and (not isinstance(args["amount"], int) or args["amount"] <= 0):
            return "bad_amount"
        return None

    def call(self, tool, args, fn, idem_key=None):
        err = self.validate(tool, args)
        if err:
            return {"ok": False, "class": "validation", "error": err, "attempts": 0}   # 不调用 fn
        if not self.breaker.allow(self.clock):
            return {"ok": False, "class": "circuit_open", "attempts": 0}
        attempts = 0
        last = None
        while attempts <= self.retries:
            attempts += 1
            self.calls.append((tool, attempts))
            try:
                if idem_key and idem_key in self.idem_seen:
                    out = self.idem_seen[idem_key]                       # 幂等命中：不重复产生副作用
                else:
                    out = fn(self.clock, args)
                    if idem_key:
                        self.idem_seen[idem_key] = out
                last = {"ok": True, "result": out, "attempts": attempts}
                self.breaker.record(True, self.clock)
                return last
            except ToolError as e:
                last = {"ok": False, "class": type(e).__name__.lower(), "attempts": attempts, "error": str(e)}
                if not e.retryable:
                    break
                if attempts <= self.retries:
                    self.clock += 2 ** (attempts - 1)                    # 退避 1s, 2s
            except Exception as e:                                       # 异常隔离：不认识的一律包成 internal
                last = {"ok": False, "class": "internal", "attempts": attempts,
                        "error": f"{type(e).__name__}: {e}"}
                break
        self.breaker.record(False, self.clock)
        return last


if __name__ == "__main__":
    tb = ToolBox()

    # 1) 校验：缺参/非法值直接拒，fn 一次都不调
    called = []
    r = tb.call("transfer", {"amount": 50}, lambda c, a: called.append(1))
    assert r["ok"] is False and r["class"] == "validation" and r["error"] == "missing:to" and called == []
    assert tb.call("transfer", {"amount": -1, "to": "B"}, lambda c, a: called.append(1))["error"] == "bad_amount"
    assert tb.call("nope", {}, lambda c, a: called.append(1))["error"] == "unknown_tool"

    # 2) 瞬时错误：两次超时后第三次成功，退避累计 1+2=3s，attempts=3
    seq = [UpstreamTimeout("t1"), UpstreamTimeout("t2"), {"tx": "ok"}]
    def flaky(c, a):
        v = seq.pop(0)
        if isinstance(v, Exception):
            raise v
        return v
    tb2 = ToolBox()
    r = tb2.call("transfer", {"amount": 50, "to": "B"}, flaky)
    assert r["ok"] and r["attempts"] == 3 and tb2.clock == 3 and tb2.breaker.state == "closed"

    # 3) 重试耗尽：一直超时 → 3 次后返回错误信封（不抛异常）
    r = tb.call("search", {"query": "x"}, lambda c, a: (_ for _ in ()).throw(UpstreamTimeout("still down")))
    assert r["ok"] is False and r["attempts"] == 3 and r["class"] == "upstreamtimeout"

    # 4) 超时 + 幂等：扣款已执行但回包超时；重试带同一幂等键 → 副作用仍恰好一次
    bank = {"done": {}}
    def charge(c, a):
        bank["done"].setdefault(a["idem"], 0)
        if bank["done"][a["idem"]] == 0:
            bank["done"][a["idem"]] = 1
            tb.clock += 1
            raise UpstreamTimeout("response lost")          # 钱已扣，响应丢了
        return {"charged": 1}
    tb3 = ToolBox()
    r = tb3.call("transfer", {"amount": 50, "to": "B", "idem": "K-500"}, lambda c, a: charge(c, a), idem_key="K-500")
    assert r["ok"] and r["attempts"] == 2 and sum(bank["done"].values()) == 1

    # 5) 熔断：连续 3 次永久性失败 → 打开；后续请求快速失败且不再调用 fn；冷却后半开探测成功 → 关闭
    b = Breaker(threshold=3, cooldown=10)
    tb4 = ToolBox(breaker=b)
    hits = []
    def dead(c, a):
        hits.append(1)
        raise ToolError("bad request")          # 不可重试 → 每次调用只尝试 1 次
    for _ in range(3):
        assert tb4.call("search", {"query": "q"}, dead)["ok"] is False
    assert b.state == "open" and len(hits) == 3 and tb4.retries == 2
    fast = tb4.call("search", {"query": "q"}, dead)
    assert fast["ok"] is False and fast["class"] == "circuit_open" and fast["attempts"] == 0 and len(hits) == 3
    tb4.clock += 10
    assert tb4.call("search", {"query": "q"}, lambda c, a: {"rows": 1})["ok"] is True
    assert b.state == "closed"

    # 6) 异常隔离：意外异常被包成 internal，主循环的下一通调用不受影响
    r = tb.call("search", {"query": "q"}, lambda c, a: 1 / 0)
    assert r["ok"] is False and r["class"] == "internal" and "ZeroDivisionError" in r["error"]
    assert tb.call("search", {"query": "q"}, lambda c, a: {"rows": 2})["ok"] is True

    print(f"PASS: 校验0调用 / 重试退避3s / 幂等副作用1次 / 熔断3次打开+半开恢复 / 异常隔离；"
          f"累计工具尝试 {len(tb.calls)} 次")
