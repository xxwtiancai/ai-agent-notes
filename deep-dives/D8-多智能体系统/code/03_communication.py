"""
D8 / 03-通信与协议 — JSON 消息异步通信 + 结果回收 + 通信失败兜底
验证：Agent 之间只靠带 id 的 JSON 消息协作：乱序到达能按 ref 配对、重复回包能去重、
迟到超时要超时回收并触发兜底；坏消息/未知类型的消息不能把主控打崩（03/02、04、05、06）。
跑法：python deep-dives/D8-多智能体系统/code/03_communication.py
依赖：仅 Python 标准库
"""
import json


def msg(mtype, sender, payload, ref=None, mid=None):
    m = {"v": 1, "type": mtype, "from": sender, "payload": payload}
    if ref:
        m["ref"] = ref
    if mid:
        m["id"] = mid
    return json.dumps(m, ensure_ascii=False)


class Bus:
    def __init__(self):
        self.queue = []            # (recv_ts, raw)

    def post(self, raw, ts):
        self.queue.append((ts, raw))
        self.queue.sort(key=lambda x: x[0])


class Coordinator:
    def __init__(self, deadline=5):
        self.deadline = deadline
        self.sent, self.results = {}, {}
        self.dup, self.bad, self.timeouts, self.rejected = 0, 0, [], []

    def dispatch(self, task_id, todo, ts, workers):
        """派发一组子任务：worker = 目标 Agent 名。"""
        for i, w in enumerate(workers):
            rid = f"{task_id}-r{i}"
            self.sent[rid] = {"worker": w, "ts": ts, "state": "waiting"}
            todo.append((msg("task", "coord", {"task": todo, "i": i}, ref=rid, mid=rid), w))

    def collect(self, bus, now):
        """回收所有到达的消息：按 ref 配对；类型不对/解析失败隔离；超时未回 → 兜底。"""
        while bus.queue and bus.queue[0][0] <= now:
            _, raw = bus.queue.pop(0)
            try:
                m = json.loads(raw)
                assert isinstance(m, dict) and m.get("type") and m.get("ref")
            except (json.JSONDecodeError, AssertionError):
                self.bad += 1
                continue
            if m["type"] != "result":
                self.rejected.append(m["type"])       # 不是回包类型 → 记下但不匹配
                continue
            rid = m["ref"]
            if rid not in self.sent:
                self.bad += 1
                continue
            if rid in self.results:
                self.dup += 1                          # 重复回包：以第一条为准
                continue
            self.results[rid] = m["payload"]
            self.sent[rid]["state"] = "done"
        # 超时回收 + 兜底
        for rid, meta in self.sent.items():
            if meta["state"] == "waiting" and now - meta["ts"] > self.deadline:
                meta["state"] = "timeout"
                self.timeouts.append(rid)
                self.results[rid] = {"fallback": True, "note": f"{meta['worker']} 未在期限内回包，降级结果"}
        return self.results


if __name__ == "__main__":
    c = Coordinator(deadline=5)
    bus = Bus()
    out = []
    c.dispatch("T1", out, ts=0, workers=["research", "analysis", "writing"])

    # 乱序到达：后发的先回、先发的后回
    bus.post(msg("result", "writing", {"text": "初稿"}, ref="T1-r2"), 1)
    bus.post(msg("result", "research", {"facts": ["a", "b"]}, ref="T1-r0"), 2)
    # 重复回包（writing 又发了一次，内容不同）：必须被去重，保留第一条
    bus.post(msg("result", "writing", {"text": "另一版"}, ref="T1-r2"), 2.5)
    # 坏消息 + 非 result 类型：不崩，计入隔离计数
    bus.post("{not json", 2.6)
    bus.post(msg("heartbeat", "analysis", {}, ref="T1-r1"), 2.7)

    res = c.collect(bus, now=3)
    assert res["T1-r2"] == {"text": "初稿"}                  # 按 ref 配对，乱序无影响
    assert res["T1-r0"] == {"facts": ["a", "b"]}
    assert c.dup == 1 and c.bad == 1 and c.rejected == ["heartbeat"]
    assert c.sent["T1-r2"]["state"] == "done" and c.sent["T1-r1"]["state"] == "waiting"

    # analysis 一直没回包 → 到期（now - 0 > 5）触发超时兜底
    res = c.collect(bus, now=6)
    assert c.sent["T1-r1"]["state"] == "timeout" and c.timeouts == ["T1-r1"]
    assert res["T1-r1"]["fallback"] is True
    assert len(res) == 3                                    # 3 个子任务都有可继续用的结果（2 真 + 1 降级）

    # 超时后的迟到回包：不再覆盖兜底结果
    bus.post(msg("result", "analysis", {"late": True}, ref="T1-r1"), 7)
    res = c.collect(bus, now=8)
    assert res["T1-r1"]["fallback"] is True                 # 超时通道已关闭

    # 全链路 JSON 可序列化：跨进程/跨语言传递不丢字段
    raw = msg("task", "coord", {"task": "x"}, ref="R-1", mid="M-1")
    assert json.loads(raw) == {"v": 1, "type": "task", "from": "coord", "payload": {"task": "x"},
                               "ref": "R-1", "id": "M-1"}

    print(f"PASS: 3 子任务乱序+重复+坏消息+超时全部回收；去重 {c.dup}、隔离坏消息 {c.bad}、"
          f"超时兜底 {len(c.timeouts)}；迟到的回包未污染结果")
