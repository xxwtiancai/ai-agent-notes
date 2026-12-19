# JSON-RPC交互细节

> **一句话结论**：A2A 的线上交互走 **JSON-RPC 2.0** —— 典型是 **`message/send` 发消息 → 拿回 task → `tasks/get` 查状态 / 取消 → 结果按 task 取回**；流式用 SSE、回调用推送配置；**方法名与字段以当前规范版本为准**。*（依据：A2A 规范，访问日期 2026-12-18）*

- **深度**：◆
- **所属**：[[D7-工具与协议生态]] / 06-A2A与Agent间协议
- **依赖**：[[03-多Agent通信协议设计]]
- **后续**：[[06-任务生命周期与结果回收]]

---

## 0. 这个问题在问什么

「JSON-RPC 这一层怎么交互？」—— 了解即可：消息类型、错误、与 D8 的接口。

## 1. 核心框架

```
一次委托（最简流程）

  Client Agent                          Remote Agent
       │  message/send (JSON-RPC)  ──▶
       │◀── result: { task: {id, status, ...} }
       │  tasks/get (taskId)       ──▶ （若还在 working，轮询）
       │◀── result: { task: {status: completed, artifacts: [...] } }
       │  （或 message/stream 用 SSE 拿进度；或配置 push 回调）
```

**消息类型表**

| 交互 | 用途 | 形态 | 备注 |
|---|---|---|---|
| 发消息（send） | 发起委托 | JSON-RPC request/response | 可能直接返回 completed |
| 流式（stream） | 进度与中间结果 | SSE | 以规范方法名为准 |
| 查状态（get） | 轮询 task | JSON-RPC request | 幂等 |
| 取消（cancel） | 中止 task | JSON-RPC request | 取消后状态可查 |
| 推送配置（push） | 长任务回调 | JSON-RPC request | 需鉴权与回调地址校验 |

**错误处理**：JSON-RPC 标准错误（解析错误 / 无效请求 / 方法不存在 / 参数无效）与任务级失败（任务 status=failed）要**分开**：

| 层 | 表现 | 谁来处理 |
|---|---|---|
| 协议层错误 | JSON-RPC `error` 对象 | 客户端重试 / 修正请求 |
| 任务层失败 | task status=failed + 原因 | 上层决定改任务还是换 Agent |
| 传输层错误 | 超时 / 断连 | 按幂等键重试 |

## 2. 最小模板

```python
def rpc(method: str, params: dict, rid: int = 1) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "method": method, "params": params}

def rpc_error(rid: int, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}

# 典型调用序列
send = rpc("message/send", {"message": {"role": "user",
                                        "parts": [{"type": "text", "text": "审核退款"}]}})
assert send["method"] == "message/send" and send["jsonrpc"] == "2.0"
q = rpc("tasks/get", {"taskId": "t-123"}, rid=2)
assert q["params"]["taskId"] == "t-123"

err = rpc_error(2, -32601, "Method not found")
assert "error" in err and err["error"]["code"] == -32601
# 任务层失败放在 result 里，不放 JSON-RPC error
task_failed = {"jsonrpc": "2.0", "id": 2,
               "result": {"task": {"id": "t-123", "status": "failed",
                                   "error": "退款金额超过上限"}}}
assert "error" not in task_failed and task_failed["result"]["task"]["status"] == "failed"
print(send)
```

## 3. 变体与权衡

| 方式 | 延迟 | 复杂度 | 何时用 |
|---|---|---|---|
| 同步 send 等待结果 | 低 | 低 | 秒级任务 |
| 抛 task + 轮询 get | 中 | 中 | 长任务 |
| stream（SSE） | 低（推送） | 中 | 需要进度 |
| push 回调 | 低（回调） | 高（回调鉴权） | 分钟级长任务 |

**选择判据**：**能短就同步 `send`；超过秒级就抛 task + 轮询；需要实时进度再上 stream/push。**

## 4. 坑与边界

- ⚠️ **只列 API 不讲错误分层** —— 施工图常见错误；协议错误与任务失败要分开。
- ⚠️ **不标规范版本** —— 方法名随版本可能变化，引用时标版本与访问日期。
- ⚠️ **轮询没有退避** —— 高频轮询压垮对端；要间隔 + 上限。
- ⚠️ **越界写协作模式** —— 调度拓扑归 D8 · 03。
- **边界**：生命周期见 [[06-任务生命周期与结果回收]]；鉴权见 D6 · 04。

## 5. 面试问答

**Q：A2A 的 JSON-RPC 交互大概长什么样？**

**A**：走 JSON-RPC 2.0：客户端用 `message/send` 发消息，返回一个 task（可能已完成，也可能 working）；之后 `tasks/get` 轮询状态，`tasks/cancel` 取消；需要进度可用流式（SSE），长任务也可以配推送回调。要点是错误分层：JSON-RPC 的 error 表示协议层问题（方法不存在、参数非法），任务层失败放在 result 里的 task.status=failed —— 不然上层分不清该重试还是改任务。具体方法名以规范版本为准。

> **追问**：轮询和推送怎么选？
> **A**：秒级任务直接等结果；几分钟的任务轮询就够（加退避）；更长的用推送回调，减少无用轮询，但要处理回调地址校验与鉴权，且要有回调失败时的兜底（回退到轮询）。

## 6. 关联卡片

- [[03-多Agent通信协议设计]]
- [[06-任务生命周期与结果回收]]
- [[01-A2A是什么与Agent-Card]]

## 待补 TODO

- [ ] 核对 A2A 规范方法名（message/send、tasks/get、tasks/cancel 是否如此拼写）与错误码
- [ ] 补 stream 的事件格式（标版本）
