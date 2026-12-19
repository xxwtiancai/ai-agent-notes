"""
D2 / 02-01..06 — 策略管道：校验 → 权限 → 审批 → 沙箱 → 裁剪 → 审计
验证：
  1) 任一层失败立即短路，executor 一次都不会被调用（无副作用）
  2) 高危工具必须过审批回调；需要沙箱的工具在无沙箱环境被拒
  3) 大输出被裁剪并落盘成 ref；每步都进审计（含 stage、决策、原因）
跑法：python deep-dives/D2-Harness工程/code/03_policy_pipeline.py
依赖：标准库
"""

TOOLS = {
    "read_doc":   {"risk": "low",    "params": {"doc_id": str},                     "sandbox": False},
    "write_file": {"risk": "medium", "params": {"path": str, "text": str},         "sandbox": False},
    "refund":     {"risk": "high",   "params": {"order_id": str, "amount": int},   "sandbox": False},
    "shell":      {"risk": "high",   "params": {"cmd": str},                       "sandbox": True},
}
PERMISSIONS = {"assistant": set(TOOLS), "viewer": {"read_doc"}}
STAGES = ["validate", "authorize", "approve", "sandbox", "trim", "audit"]


class Pipeline:
    def __init__(self, executor, *, sandbox_ok=False, approve=lambda tool, args: False):
        self.executor = executor            # 真正执行工具的函数（测试里统计调用次数）
        self.sandbox_ok = sandbox_ok
        self.approve = approve              # 人工/规则审批回调：返回 True 才放行
        self.store: dict[str, str] = {}     # 大输出落盘区（内存模拟对象存储）
        self.audit: list[dict] = []
        self.exec_calls: list[str] = []

    def _log(self, tool, role, stage, decision, reason, **extra):
        self.audit.append({"tool": tool, "role": role, "stage": stage,
                           "decision": decision, "reason": reason, **extra})

    def run(self, role: str, tool: str, args: dict) -> dict:
        passed = []
        spec = TOOLS.get(tool)
        # ① validate
        if not spec:
            self._log(tool, role, "validate", "deny", "未知工具"); return self._deny("validate", "未知工具")
        bad = []
        for k, typ in spec["params"].items():
            if k not in args:
                bad.append(f"缺少 {k}")
            elif not isinstance(args[k], typ) or isinstance(args[k], bool):
                bad.append(f"{k} 应为 {typ.__name__}")
        if bad:
            reason = "; ".join(bad)
            self._log(tool, role, "validate", "deny", reason); return self._deny("validate", reason)
        passed.append("validate")
        # ② authorize
        if tool not in PERMISSIONS.get(role, set()):
            self._log(tool, role, "authorize", "deny", f"{role} 无权调用 {tool}")
            return self._deny("authorize", f"{role} 无权调用 {tool}", passed)
        passed.append("authorize")
        # ③ approve（高危必须显式批准）
        if spec["risk"] == "high":
            if not self.approve(tool, args):
                self._log(tool, role, "approve", "deny", "高危操作未获批准")
                return self._deny("approve", "高危操作未获批准", passed)
            self._log(tool, role, "approve", "allow", "审批通过")
        passed.append("approve")
        # ④ sandbox
        if spec["sandbox"] and not self.sandbox_ok:
            self._log(tool, role, "sandbox", "deny", "该工具必须在沙箱中运行")
            return self._deny("sandbox", "该工具必须在沙箱中运行", passed)
        passed.append("sandbox")
        # ⑤ 执行 + trim
        self.exec_calls.append(tool)
        raw = str(self.executor(tool, args))
        output, ref = raw, None
        if len(raw) > 80:
            ref = f"ref-{len(self.store) + 1}"
            self.store[ref] = raw
            output = raw[:60] + f"…[已卸载 {len(raw)} 字符，ref={ref}]"
        passed.append("trim")
        self._log(tool, role, "trim", "allow", "输出裁剪" if ref else "输出原样", ref=ref)
        # ⑥ audit 汇总一条执行记录
        self._log(tool, role, "audit", "allow", "已执行", ref=ref, out_len=len(raw))
        passed.append("audit")
        return {"ok": True, "stage": "done", "reason": "", "output": output, "ref": ref, "passed": passed}

    def _deny(self, stage, reason, passed=()):
        return {"ok": False, "stage": stage, "reason": reason, "output": None, "ref": None, "passed": list(passed)}


if __name__ == "__main__":
    def fake_executor(tool, args):
        if tool == "read_doc":
            return "手册正文：" + "退款规则 " * 40          # 超长输出
        return f"executed:{tool}:{args}"

    p = Pipeline(fake_executor, sandbox_ok=False, approve=lambda t, a: a.get("amount", 0) <= 100)
    # ① 未知工具 / 参数错误
    r = p.run("assistant", "nope", {})
    assert not r["ok"] and r["stage"] == "validate"
    r = p.run("assistant", "refund", {"order_id": "o1"})
    assert not r["ok"] and r["stage"] == "validate" and "缺少 amount" in r["reason"]
    # ② 权限
    r = p.run("viewer", "write_file", {"path": "a.txt", "text": "x"})
    assert not r["ok"] and r["stage"] == "authorize"
    # ③ 审批：300 元被拒，50 元放行
    r = p.run("assistant", "refund", {"order_id": "o1", "amount": 300})
    assert not r["ok"] and r["stage"] == "approve"
    r = p.run("assistant", "refund", {"order_id": "o1", "amount": 50})
    assert r["ok"] and r["output"].startswith("executed:refund")
    # ④ 沙箱：无沙箱拒 shell；有沙箱放行
    r = p.run("assistant", "shell", {"cmd": "ls"})
    assert not r["ok"] and r["stage"] == "sandbox"
    p.sandbox_ok = True
    r = p.run("assistant", "shell", {"cmd": "ls"})
    assert r["ok"] and r["output"] == "executed:shell:{'cmd': 'ls'}"
    # ⑤ 裁剪：长输出落盘并给 ref；短输出原样
    r = p.run("assistant", "read_doc", {"doc_id": "handbook"})
    assert r["ok"] and r["ref"] and "已卸载" in r["output"] and len(p.store[r["ref"]]) > 80
    r = p.run("viewer", "read_doc", {"doc_id": "handbook"})
    assert r["ok"] and r["passed"] == STAGES
    # ⑥ 副作用检查：被拒的调用从未到达 executor
    assert p.exec_calls.count("refund") == 1 and p.exec_calls.count("shell") == 1
    assert "write_file" not in p.exec_calls and len(p.exec_calls) == 4
    denied = [a for a in p.audit if a["decision"] == "deny"]
    assert {a["stage"] for a in denied} == {"validate", "authorize", "approve", "sandbox"}
    assert len(p.audit) > 10
    print("executor 调用记录:", p.exec_calls)
    print("拒绝发生在阶段:", sorted({a["stage"] for a in denied}))
    print("审计条数:", len(p.audit), "| 落盘 ref:", list(p.store))
    print("结论：六段管道逐层短路 + 审计留痕 + 无沙箱不放行 自测通过")
