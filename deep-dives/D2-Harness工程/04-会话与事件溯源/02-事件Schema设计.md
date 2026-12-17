# 事件 Schema 设计

> **一句话结论**：事件是最小的事实记录 —— 每条要有 **id / ts / type / payload / version** 五要素；schema 要**版本化**（可演进）、**append-only**（不可改）、**可回放**（足以重建状态）。

- **深度**：★★★
- **所属**：[[D2-Harness工程]] / 04-会话与事件溯源
- **依赖**：[[01-状态定义与状态机]]
- **后续**：[[03-事件溯源与replay]]

---

## 0. 这个问题在问什么

「事件 Schema 怎么设计」—— 这是事件溯源的地基；schema 设计不好，回放与恢复都做不了。

## 1. 核心框架

```
一条事件（最小五要素）

  { id: 唯一, ts: 时间, type: 类型, payload: 内容, v: schema 版本 }

事件类型（Agent 场景）
  user_msg · llm_response · tool_call · tool_result · state_change · error · final

三条铁律
  ① append-only：只追加不修改
  ② 版本化：v 字段 + 兼容策略（新增字段可缺省）
  ③ 可回放：仅凭事件就能重建状态（payload 要自包含）
```

## 2. 最小模板

```python
import time, uuid

def event(e_type, payload, v=1):
    return {"id": uuid.uuid4().hex[:8], "ts": time.time(), "type": e_type, "payload": payload, "v": v}

LOG = []
LOG.append(event("user_msg", {"text": "查天气"}))
LOG.append(event("tool_call", {"tool": "weather", "args": {"city": "北京"}}))
LOG.append(event("tool_result", {"obs": "晴"}))
LOG.append(event("final", {"text": "北京晴"}))

print(LOG[0]["type"], len(LOG))
# 可回放：仅凭事件重建状态
state = {"final": None, "calls": []}
for e in LOG:
    if e["type"] == "tool_call": state["calls"].append(e["payload"]["tool"])
    if e["type"] == "final": state["final"] = e["payload"]["text"]
print(state)
assert state["final"] == "北京晴" and state["calls"] == ["weather"]
```

## 3. 变体与权衡

| 变体 | 适用 | 代价 | 何时不用 |
|---|---|---|---|
| 存结果状态 | 简单 | 不能回放 | 要审计 |
| 事件日志 | 生产 | 存储增长 | — |
| 加 schema registry | 大团队 | 要维护 | 小项目 |

**选择判据**：**要回放/审计 → 事件日志 + 版本化；payload 自包含。**

## 4. 坑与边界

- ⚠️ **事件不 append-only** —— 事件溯源失效。
- ⚠️ **payload 不自包含** —— 回放重建不了状态。
- ⚠️ **不版本化** —— 改 schema 读不了旧日志。

## 5. 面试问答

**Q：事件 Schema 怎么设计？**

**A**：五要素：id / ts / type / payload / v（版本）。类型有 user_msg、llm_response、tool_call、tool_result、state_change、error、final。三条铁律：append-only、版本化、payload 自包含（可回放重建状态）。

> **追问**：schema 改了旧事件怎么办？
> **答**：v 字段 + 向后兼容（新字段可缺省）+ 回放时按版本做迁移/适配。

## 6. 关联卡片

- [[01-状态定义与状态机]]
- [[03-事件溯源与replay]]
- 深潜：[[D4-可观测性]]（轨迹 Schema）
- 入门版：[[02-事件Schema设计]]

## 待补 TODO

- [ ] 补完整事件类型表
- [ ] 补版本兼容策略
