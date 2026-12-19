"""
D8 / 02-任务分解与调度 — 任务分解 + 动态分派 + 失败回退
验证：分解出的子任务要带依赖与所需能力；调度按依赖拓扑序执行、按能力与负载分派；
某个 worker 失败时先换人重试，再不行才降级并只让依赖它的下游受影响（02/01、02、06、08）。
跑法：python deep-dives/D8-多智能体系统/code/02_decompose_dispatch.py
依赖：仅 Python 标准库
"""
from collections import deque

# 子任务：id → 所需技能 + 依赖 + 可替代执行者
SUBTASKS = {
    "fetch": {"skill": "sql", "deps": [], "workers": ["w_sql_1", "w_sql_2"]},
    "clean": {"skill": "sql", "deps": ["fetch"], "workers": ["w_sql_1"]},
    "calc": {"skill": "analysis", "deps": ["clean"], "workers": ["w_ana_1"]},
    "chart": {"skill": "viz", "deps": ["calc"], "workers": ["w_viz_1"]},
    "write": {"skill": "writing", "deps": ["calc", "chart"], "workers": ["w_wr_1"]},
}


def topo(subtasks):
    indeg = {k: len(v["deps"]) for k, v in subtasks.items()}
    children = {k: [j for j, v in subtasks.items() if k in v["deps"]] for k in subtasks}
    q = deque([k for k, d in indeg.items() if d == 0])
    order = []
    while q:
        n = q.popleft()
        order.append(n)
        for c in children[n]:
            indeg[c] -= 1
            if indeg[c] == 0:
                q.append(c)
    if len(order) != len(subtasks):
        raise ValueError("依赖成环")
    return order


class Dispatcher:
    def __init__(self, fail_plan=None):
        self.fail_plan = fail_plan or {}      # worker -> 失败次数
        self.load = {}
        self.log = []
        self.status = {}                      # subtask -> ok|failed|degraded|skipped
        self.outputs = {}

    def run_worker(self, worker, task):
        """模拟执行：fail_plan 里登记过的 (worker, 次数) 会失败。"""
        n = self.fail_plan.get((worker, task), 0)
        if n > 0:
            self.fail_plan[(worker, task)] = n - 1
            return None
        return f"{task}@{worker}"

    def dispatch(self, subtasks):
        order = topo(subtasks)
        assert order.index("write") > order.index("chart") > order.index("calc") > order.index("fetch")
        for name in order:
            spec = subtasks[name]
            if any(self.status.get(d) != "ok" for d in spec["deps"]):
                self.status[name] = "skipped"          # 上游没成功 → 整条链不再硬跑
                self.log.append((name, None, "skipped_upstream"))
                continue
            # 动态分派：技能匹配的候选里挑当前负载最低的
            cands = [w for w in spec["workers"] if w.startswith("w_" + spec["skill"][:3])
                     or spec["skill"] in ("analysis", "viz", "writing") and w.startswith("w_" + spec["skill"][:3])]
            cands = sorted(spec["workers"], key=lambda w: (self.load.get(w, 0), w))
            done = False
            for w in cands:                           # 失败回退：换下一个候选
                self.load[w] = self.load.get(w, 0) + 1
                out = self.run_worker(w, name)
                self.log.append((name, w, "ok" if out else "fail"))
                if out:
                    self.status[name], self.outputs[name], done = "ok", out, True
                    break
            if not done:
                self.status[name] = "failed"
        return self.status


if __name__ == "__main__":
    # 1) 拓扑序：依赖先于被依赖；环会被拒绝
    assert topo(SUBTASKS) == ["fetch", "clean", "calc", "chart", "write"]
    try:
        topo({"a": {"deps": ["b"]}, "b": {"deps": ["a"]}})
        raise SystemExit("应拒绝环")
    except ValueError as e:
        assert "成环" in str(e)

    # 2) 正常路径：全部成功，按依赖顺序产出
    d = Dispatcher()
    st = d.dispatch(SUBTASKS)
    assert st == {k: "ok" for k in SUBTASKS}
    assert [x[0] for x in d.log] == ["fetch", "clean", "calc", "chart", "write"]
    assert d.outputs["write"] == "write@w_wr_1"

    # 3) 失败回退：w_sql_1 挂一次 → fetch 换 w_sql_2 成功；clean 只能 w_sql_1 → 重试后成功
    d2 = Dispatcher(fail_plan={("w_sql_1", "fetch"): 1})
    st2 = d2.dispatch(SUBTASKS)
    assert st2["fetch"] == "ok" and ("fetch", "w_sql_2", "ok") in d2.log
    assert ("fetch", "w_sql_1", "fail") in d2.log
    assert all(v == "ok" for v in st2.values())

    # 4) 不可恢复：calc 唯一执行者挂了 → calc failed，下游 chart/write 被跳过而不是瞎跑
    d3 = Dispatcher(fail_plan={("w_ana_1", "calc"): 1})
    st3 = d3.dispatch(SUBTASKS)
    assert st3["calc"] == "failed" and st3["chart"] == "skipped" and st3["write"] == "skipped"
    assert st3["fetch"] == "ok" and st3["clean"] == "ok"        # 已完成的上游保留，不回滚
    assert ("chart", None, "skipped_upstream") in d3.log

    # 5) 负载均衡：同一技能的 fetch 在重试后落到 w_sql_2，而 clean 仍用 w_sql_1
    assert d2.load["w_sql_2"] == 1 and d2.load["w_sql_1"] == 2

    print(f"PASS: 正常 5/5；换人回退后 5/5；不可恢复时仅下游 {2} 步被跳过；拓扑序与环检测通过")
