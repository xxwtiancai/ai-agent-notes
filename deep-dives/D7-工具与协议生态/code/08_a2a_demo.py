"""
D7 / 06-A2A与Agent间协议 — Agent Card + JSON-RPC 最小交互
验证：一个 A2A 风格的最小服务端要能：发布 Agent Card（能力与技能声明）、按 JSON-RPC
接收任务消息并推进任务状态机（submitted→working→input-required→completed）、
按 taskId 续谈与查询结果（06-A2A与Agent间协议/01、04、06）。
跑法：python deep-dives/D7-工具与协议生态/code/08_a2a_demo.py
依赖：仅 Python 标准库
"""
import json
import uuid

AGENT_CARD = {
    "name": "出行助手", "description": "查汇率与订机票的示例 Agent", "url": "http://localhost:9999/a2a",
    "version": "0.1.0", "capabilities": {"streaming": False, "pushNotifications": False},
    "defaultInputModes": ["text/plain"], "defaultOutputModes": ["text/plain"],
    "skills": [
        {"id": "fx", "name": "汇率换算", "description": "把外币金额换算成人民币",
         "examples": ["把 100 美元换成人民币"]},
        {"id": "flight", "name": "机票预订", "description": "预订国内机票，需要出发地与目的地",
         "examples": ["从北京订一张去上海的机票"]},
    ],
}


def text_of(message):
    return "".join(p.get("text", "") for p in message.get("parts", []) if p.get("kind") == "text").strip()


class TaskStore:
    def __init__(self):
        self.tasks = {}

    def run(self, text, task_id=None):
        """极简任务状态机：按意图分派；信息不足时进入 input-required，补齐后续谈到 completed。"""
        if task_id:                                  # 续谈：合并上一轮与本次输入
            t = self.tasks[task_id]
            if t["status"]["state"] == "completed":
                return t                             # 幂等：已完成的再发不重复执行
            text = t["_pending"] + "；" + text
        else:
            task_id = "task-" + uuid.uuid4().hex[:6]
            t = {"id": task_id, "status": {"state": "submitted"}, "artifacts": [], "history": []}
            self.tasks[task_id] = t
        t["status"]["state"] = "working"
        t["history"].append(text)
        if "美元" in text or "汇率" in text:
            t["status"]["state"] = "completed"
            t["artifacts"] = [{"artifactId": "art-1", "parts": [{"kind": "text", "text": "100 USD = 712 CNY（示例汇率）"}]}]
            t.pop("_pending", None)
        elif "机票" in text or "订" in text:
            if "从" in text:
                t["status"]["state"] = "completed"
                t["artifacts"] = [{"artifactId": "art-2", "parts": [{"kind": "text", "text": "已预订：北京→上海 周五 08:00"}]}]
                t.pop("_pending", None)
            else:
                t["_pending"] = text
                t["status"] = {"state": "input-required", "message": "请补充出发地和目的地"}
        else:
            t["status"] = {"state": "failed", "message": "不支持的请求"}
        return t


STORE = TaskStore()


def rpc(req):
    """JSON-RPC 2.0 分发：message/send、tasks/get。"""
    if req.get("jsonrpc") != "2.0" or "id" not in req:
        return {"jsonrpc": "2.0", "id": req.get("id"), "error": {"code": -32600, "message": "Invalid Request"}}
    rid, method, params = req["id"], req.get("method"), req.get("params") or {}
    if method == "message/send":
        msg = params.get("message") or {}
        if msg.get("role") != "user" or not text_of(msg):
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": "message.parts 不能为空"}}
        t = STORE.run(text_of(msg), params.get("taskId"))
        return {"jsonrpc": "2.0", "id": rid, "result": t}
    if method == "tasks/get":
        t = STORE.tasks.get(params.get("id"))
        if t is None:
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32001, "message": "Task not found"}}
        return {"jsonrpc": "2.0", "id": rid, "result": t}
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "Method not found"}}


def send(text, task_id=None):
    r = rpc({"jsonrpc": "2.0", "id": 1, "method": "message/send",
             "params": {"message": {"role": "user", "taskId": task_id,
                                    "parts": [{"kind": "text", "text": text}]},
                        **({"taskId": task_id} if task_id else {})}})
    return r


if __name__ == "__main__":
    # 1) Agent Card：字段齐备，技能有 id/name/description/examples
    for k in ("name", "description", "url", "version", "capabilities", "skills", "defaultInputModes"):
        assert k in AGENT_CARD
    assert all({"id", "name", "description", "examples"} <= set(s) for s in AGENT_CARD["skills"])
    card_json = json.dumps(AGENT_CARD, ensure_ascii=False)
    assert "http://" in card_json and len(AGENT_CARD["skills"]) == 2

    # 2) 一次到位的任务：host→submitted→working→completed，带 artifact
    r = send("把 100 美元换成人民币")
    assert "error" not in r and r["result"]["status"]["state"] == "completed"
    art = r["result"]["artifacts"][0]["parts"][0]["text"]
    assert "712" in art and r["result"]["history"] == ["把 100 美元换成人民币"]

    # 3) 信息不足的任务：进入 input-required（带回 question），暂不产出 artifact
    r1 = send("帮我订一张机票")
    tid = r1["result"]["id"]
    assert r1["result"]["status"]["state"] == "input-required"
    assert "出发地" in r1["result"]["status"]["message"] and r1["result"]["artifacts"] == []

    # 4) 按 taskId 续谈：补齐信息 → completed；tasks/get 能查到同一任务
    r2 = send("从北京出发", tid)
    assert r2["result"]["id"] == tid and r2["result"]["status"]["state"] == "completed"
    assert "北京" in r2["result"]["artifacts"][0]["parts"][0]["text"]
    got = rpc({"jsonrpc": "2.0", "id": 9, "method": "tasks/get", "params": {"id": tid}})
    assert got["result"]["status"]["state"] == "completed"
    # 重复发送已完成任务 → 幂等，不再追加执行
    r3 = send("从北京出发", tid)
    assert r3["result"]["status"]["state"] == "completed" and len(r3["result"]["history"]) == 2

    # 5) 错误路径：不存在的任务 / 空消息 / 未知方法 / 非法 jsonrpc
    assert rpc({"jsonrpc": "2.0", "id": 1, "method": "tasks/get", "params": {"id": "nope"}})["error"]["code"] == -32001
    assert send("")["error"]["code"] == -32602
    assert rpc({"jsonrpc": "2.0", "id": 2, "method": "tasks/cancel"})["error"]["code"] == -32601
    assert rpc({"jsonrpc": "1.0", "id": 3, "method": "message/send"})["error"]["code"] == -32600

    # 6) 能力声明与实际一致：streaming=False → 没有流式方法；未知请求进 failed 状态
    assert AGENT_CARD["capabilities"]["streaming"] is False
    r6 = send("今天天气怎么样")
    assert r6["result"]["status"]["state"] == "failed"

    print(f"PASS: Agent Card 校验通过；任务状态机 completed / input-required→completed / failed 全路径通过；"
          f"任务数 {len(STORE.tasks)}")
