# 多Agent通信协议设计

> **一句话结论**：Agent 间通信协议要定**五件事**：**消息与任务语义（task 而不是 request）**、**结构化内容（parts / 多模态）**、**错误语义**、**超时与取消**、**幂等与关联 ID**；**协作模式（谁指挥谁）归 D8 · 03**，本卡只讲**协议层设计**。*（规范依据：A2A 规范，访问日期 2026-12-18；具体字段以规范为准，待核实）*

- **深度**：★★★
- **所属**：[[D7-工具与协议生态]] / 06-A2A与Agent间协议
- **依赖**：[[02-A2A与MCP的关系]]
- **后续**：[[06-任务生命周期与结果回收]]、[[04-JSON-RPC交互细节]]

---

## 0. 这个问题在问什么

「要设计一套 Agent 间通信协议，必须定哪些东西？」—— 不是选 JSON-RPC 就完，要定语义。

## 1. 核心框架

```
协议五要素（缺一个就会在真实协作里出问题）

  ① 交互单位：task（有 id、状态、可查、可取消）而不是一次 request/response
  ② 内容结构：message 由 parts 组成（文本 / 文件 / 结构化数据）
  ③ 错误语义：区分「任务失败」「拒绝」「非法请求」「临时不可用」
  ④ 超时与取消：任务超时谁负责、怎么 cancel、取消后状态是什么
  ⑤ 幂等与关联：task id + 幂等键；结果按 task 取回；关联父任务
```

**设计要点表**

| 要素 | 设计选项 | 建议 | 坑 |
|---|---|---|---|
| 交互单位 | 同步 RPC / 异步 task | 默认 task（长任务可查状态） | 只用同步 → 长任务断连即丢 |
| 内容格式 | 纯文本 / parts 多类型 | parts 数组 + mime 类型 | 纯文本拼接丢结构 |
| 错误语义 | 单一 error / 分类错误 | 区分 failed / rejected / invalid / unavailable | 把业务失败当传输错误 |
| 超时 | 客户端设 / 服务端设 | 两端都设，服务端兜底 | 一端没超时 → 悬挂 |
| 取消 | 不支持 / 显式 cancel | 支持 cancel 且状态可查 | 取消后还继续执行 |
| 幂等 | 无 / 幂等键 | 同 task id 不重复执行 | 重试导致重复任务 |
| 关联 | 无 | parent_task_id 串起委托链 | 跨 Agent 审计断链 |

## 2. 最小模板

```python
import uuid

def make_task(from_agent: str, to_agent: str, text: str,
              parent: str | None = None) -> dict:
    return {"task_id": uuid.uuid4().hex[:8],
            "from": from_agent, "to": to_agent,
            "parts": [{"type": "text", "text": text}],
            "parent_task_id": parent,
            "status": "submitted"}

def validate_task(t: dict) -> list[str]:
    errs = []
    for k in ("task_id", "from", "to", "parts", "status"):
        if not t.get(k):
            errs.append(f"缺少 {k}")
    if not isinstance(t.get("parts"), list) or not t["parts"]:
        errs.append("parts 必须是非空数组")
    if t.get("status") not in {"submitted", "working", "completed", "failed", "canceled", "input_required"}:
        errs.append("非法状态")
    return errs

t = make_task("orchestrator", "order-agent", "请审核订单 SO-1024 的退款")
assert validate_task(t) == []
assert t["status"] == "submitted"
assert validate_task({**t, "parts": []}) == ["parts 必须是非空数组"]
print(t["task_id"])
```

## 3. 变体与权衡

| 风格 | 实现成本 | 适用 | 何时不用 |
|---|---|---|---|
| 同步 RPC（一问一答） | 低 | 秒级以内的任务 | 长任务、需要可查询 |
| 异步 task + 轮询 | 中 | 大多数委托 | 极低延迟要求 |
| task + 流式（SSE） | 中高 | 需要中间进度 | 对端不支持流式 |
| task + push 回调 | 高 | 长任务 / 回调驱动 | 无公网回调地址 |

**选择判据**：**任务可能超过「一次请求生命周期」就一定要用 task 模型**，并把状态查询与取消做出来。

## 4. 坑与边界

- ⚠️ **越界写多 Agent 协作模式** —— 谁调度谁、中心化还是去中心化归 D8 · 03；本卡只讲协议要素。
- ⚠️ **不标规范版本** —— A2A 引用要标版本与访问日期。
- ⚠️ **没有取消语义** —— 任务无处取消会长期挂起占资源。
- ⚠️ **重试不带幂等键** —— 重复委托会执行两次（与 07 · 02 同一个坑）。
- ⚠️ **错误全归一类** —— 业务失败 vs 传输失败混淆，上层无法决定重试还是放弃。
- **边界**：生命周期见 [[06-任务生命周期与结果回收]]；权限与委托衰减见 D6 · 04。

## 5. 面试问答

**Q：设计 Agent 间通信协议，要考虑哪些点？**

**A**：五个要素：交互单位用 task 而不是一次请求（有 id、状态、可查可取消）；内容用 parts 数组承载多模态而不是拼文本；错误语义分类（任务失败 / 拒绝 / 非法 / 临时不可用），上层才知道该重试还是放弃；超时与取消两端都要设、且取消后状态可查；幂等（task id 做幂等键）与关联（parent_task_id 串起委托链供审计）。协作模式如谁调度谁、中心化还是去中心化归 D8，协议层只定消息与任务语义。

> **追问**：为什么强调 task 而不是同步 RPC？
> **A**：Agent 任务常常跨分钟、跨模型调用，同步 RPC 一断连结果就丢；task 模型让结果可查询、可恢复、可取消，也让流式进度和 push 回调有地方挂。

## 6. 关联卡片

- [[02-A2A与MCP的关系]]
- [[06-任务生命周期与结果回收]]
- [[04-JSON-RPC交互细节]]

## 待补 TODO

- [ ] 核对 A2A 规范中 message/parts 的精确字段（标版本与日期）
- [ ] 补「错误语义分类」与 HTTP/JSON-RPC 错误码的映射
