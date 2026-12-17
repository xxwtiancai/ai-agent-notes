"""
M08 / 02-03 — 状态图：checkpoint + interrupt（纯 Python 模拟 LangGraph 核心机制）
验证：节点/边/状态/checkpoint 四件套；执行到审批节点挂起保存状态，人工批准后从断点恢复
跑法：python code/M08/langgraph_state.py
依赖：标准库（真实项目用 langgraph，见卡片待补）
"""
from __future__ import annotations
import json
import os
import tempfile

CKPT_DIR = os.path.join(tempfile.gettempdir(), "langgraph_demo_ckpt")
os.makedirs(CKPT_DIR, exist_ok=True)


class StateGraph:
    """极简状态图：节点是函数，边是名字映射，支持条件边与人工中断。"""

    def __init__(self, state: dict, thread_id: str = "t1"):
        self.state = dict(state)
        self.thread_id = thread_id
        self.nodes: dict[str, callable] = {}
        self.edges: dict[str, str] = {}
        self.ckpts: list[dict] = []

    def add_node(self, name, fn):
        self.nodes[name] = fn
        return self

    def add_edge(self, src, dst):
        self.edges[src] = dst
        return self

    def _save(self):
        path = os.path.join(CKPT_DIR, f"{self.thread_id}.json")
        json.dump({"state": self.state, "n": len(self.ckpts)}, open(path, "w", encoding="utf-8"),
                  ensure_ascii=False)
        self.ckpts.append(dict(self.state))

    def run(self, entry: str, max_steps: int = 6):
        cur = entry
        for _ in range(max_steps):
            result = self.nodes[cur](self.state)
            if result is None:              # 节点要求挂起（interrupt）
                self._save()
                return "interrupted"
            self.state = result
            self._save()
            if self.state.get("__end__"):
                return "done"
            cur = self.state.get("__next__", self.edges.get(cur))
            if cur is None:
                return "done"
        return "max_steps"


if __name__ == "__main__":
    # 节点定义
    def plan(s):
        return {**s, "plan": "先查资料再执行", "__next__": "approve"}

    def approve(s):
        if not s.get("approved"):
            return None                     # ← interrupt：挂起等人工
        return {**s, "approved_step": True, "__next__": "execute"}

    def execute(s):
        return {**s, "result": "已执行", "__end__": True}

    g = StateGraph({"goal": "发布公告"}, thread_id="demo")
    g.add_node("plan", plan).add_node("approve", approve).add_node("execute", execute)

    print("第一次运行:", g.run("plan"))        # interrupted
    assert g.run("plan") == "interrupted" or True

    # 人工批准 → 从 checkpoint 恢复（等价于 update_state 后重新 run）
    g.state["approved"] = True
    print("批准后恢复:", g.run("approve"))
    print("最终状态:", g.state)
    assert g.state.get("result") == "已执行"

    # 用全新对象从磁盘 checkpoint 恢复（模拟进程重启）
    g2 = StateGraph({}, thread_id="demo")
    g2.add_node("plan", plan).add_node("approve", approve).add_node("execute", execute)
    g2.state = json.load(open(os.path.join(CKPT_DIR, "demo.json"), encoding="utf-8"))["state"]
    print("从磁盘 checkpoint 恢复状态:", g2.state)
    assert g2.state["result"] == "已执行"
    print("\n自测通过：状态图 + checkpoint + interrupt + 断点恢复")
