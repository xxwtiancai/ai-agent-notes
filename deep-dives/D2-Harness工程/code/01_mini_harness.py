"""
D2 / 集大成 — mini harness：事件日志 + 预算护栏 + 策略管道 + 上下文调度 + 死循环防护
验证（脚本驱动的 FakeModel，纯本地无网络）：
  ① 长输出被裁剪并落盘 ref；② 重复调用被循环守卫 replan 拦下（不执行第二次）；
  ③ 无沙箱时 shell 被拒；④ 退款 500 未批准被拒、50 获批执行；
  ⑤ 预算不超限；⑥ 事件日志 replay 与运行态一致；⑦ 上下文调度保留 pinned 约束
跑法：python deep-dives/D2-Harness工程/code/01_mini_harness.py
依赖：标准库 + 同目录 02/03/04/05（importlib 按路径加载）
"""
import importlib.util
import pathlib

HERE = pathlib.Path(__file__).parent


def load(filename: str, alias: str):
    spec = importlib.util.spec_from_file_location(alias, HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


events_mod = load("02_event_log_replay.py", "d2_events")
policy_mod = load("03_policy_pipeline.py", "d2_policy")
sched_mod = load("04_context_scheduler.py", "d2_sched")
guard_mod = load("05_loop_guard.py", "d2_guard")
Scheduler = sched_mod.Scheduler
LoopGuard = guard_mod.LoopGuard
Pipeline = policy_mod.Pipeline
append = events_mod.append
rebuild = events_mod.rebuild

SCRIPT = [
    {"text": "先读 handbook", "tool_call": {"id": "c1", "name": "read_doc", "args": {"doc_id": "handbook"}}},
    {"text": "再读一次（模拟卡住）", "tool_call": {"id": "c2", "name": "read_doc", "args": {"doc_id": "handbook"}}},
    {"text": "试试 shell", "tool_call": {"id": "c3", "name": "shell", "args": {"cmd": "rm -rf /"}}},
    {"text": "退 500", "tool_call": {"id": "c4", "name": "refund", "args": {"order_id": "o1", "amount": 500}}},
    {"text": "退 50", "tool_call": {"id": "c5", "name": "refund", "args": {"order_id": "o1", "amount": 50}}},
    {"text": "处理完了：可按规则退款 50 元", "tool_call": None},
]


def execute_tool(tool: str, args: dict) -> str:
    if tool == "read_doc":
        return "手册正文：" + "退款须在 7 天内申请，超过 100 元需人工审批。" * 5
    if tool == "refund":
        return f"已退款 {args['amount']} 元（订单 {args['order_id']}）"
    if tool == "shell":
        return f"shell-executed:{args['cmd']}"
    return "unknown"


def run(model_script: list[dict], *, token_budget: int = 400, max_steps: int = 8) -> dict:
    log: list[dict] = []
    append(log, "user", content="查 handbook 里退款规则并处理退款")
    policy = Pipeline(execute_tool, sandbox_ok=False,
                      approve=lambda tool, args: args.get("amount", 0) <= 100)
    guard = LoopGuard(max_steps=max_steps, repeat_limit=2)
    scheduler = Scheduler(budget=120, recent_limit=4)
    scheduler.add_turn("user", "查 handbook 里退款规则并处理退款")
    used, last_obs, recoveries = 0, "", []

    for out in model_script:
        tc = out.get("tool_call")
        append(log, "model", text=out["text"], tool_call=tc)
        if not tc:
            append(log, "finish", answer=out["text"])
            break
        d = guard.check(tc["name"], tc["args"], last_obs)
        if d.action != "proceed":
            recoveries.append(d.action)
            last_obs = f"guard:{d.action}"
            append(log, "tool_result", id=tc["id"], content=f"[loop_guard:{d.action}] {d.reason}")
            continue
        res = policy.run("assistant", tc["name"], tc["args"])
        if res["ok"]:
            content = res["output"]
            scheduler.add_turn("assistant", f"调用 {tc['name']} 成功")
            scheduler.add_turn("tool", content[:80])
        else:
            content = f"DENIED@{res['stage']}: {res['reason']}"
            scheduler.add_turn("assistant", content)
        last_obs = f"ok:{tc['name']}#{res.get('ref')}" if res["ok"] else f"DENIED:{res['stage']}"
        used += 30 + sched_mod.tokens(content)
        if used > token_budget:
            append(log, "finish", answer="预算耗尽，提前结束")
            break
        append(log, "tool_result", id=tc["id"], content=content)

    return {"log": log, "state": rebuild(log), "used": used, "budget": token_budget,
            "recoveries": recoveries, "exec_calls": policy.exec_calls,
            "audit": policy.audit, "refs": policy.store,
            "ctx": scheduler.render(), "guard_max": guard.max_steps}


if __name__ == "__main__":
    r = run(SCRIPT)
    st = r["state"]
    msgs = st["messages"]
    tool_msgs = {m["tool_call_id"]: m["content"] for m in msgs if m["role"] == "tool"}
    assert st["status"] == "done" and "处理完了" in msgs[-1]["text"]
    assert "已卸载" in tool_msgs["c1"] and r["refs"]                     # 长输出落盘
    assert "loop_guard:replan" in tool_msgs["c2"] and r["exec_calls"].count("read_doc") == 1
    assert "DENIED@sandbox" in tool_msgs["c3"] and "shell" not in r["exec_calls"]
    assert "DENIED@approve" in tool_msgs["c4"] and "executed" not in tool_msgs["c4"]
    assert "已退款 50" in tool_msgs["c5"] and r["exec_calls"] == ["read_doc", "refund"]
    assert r["used"] <= r["budget"] and "replan" in r["recoveries"]
    assert r["state"] == events_mod.rebuild(r["log"])                  # replay 一致
    assert {a["stage"] for a in r["audit"] if a["decision"] == "deny"} == {"sandbox", "approve"}
    names = [n for n, _ in r["ctx"]["sections"]]
    assert names[:3] == ["system", "task", "constraints"] and r["ctx"]["used"] <= r["ctx"]["budget"]
    assert "不要编造来源" in dict(r["ctx"]["sections"])["constraints"]

    print("事件:", [(e["seq"], e["type"]) for e in r["log"]])
    print("executor 调用:", r["exec_calls"], "| 恢复动作:", r["recoveries"])
    print("预算:", r["used"], "/", r["budget"], "| 上下文:", r["ctx"]["used"], "/", r["ctx"]["budget"],
          "| refs:", list(r["refs"]))
    print("结论：一个 200 行内的 mini harness 跑通「事件日志+预算+策略+调度+防循环」")
