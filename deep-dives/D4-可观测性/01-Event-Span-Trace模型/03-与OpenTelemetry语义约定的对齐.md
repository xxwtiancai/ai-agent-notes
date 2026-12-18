# 与 OpenTelemetry 语义约定的对齐

> **一句话结论**：别完全自造字段 —— 尽量**对齐 OpenTelemetry（OTel）的语义约定**（trace_id / span_id / name / start-end time / status / attributes），自定义的才扩展；对齐的收益是**能接生态工具**（Jaeger/Zipkin/任何 OTel 后端）。

- **深度**：◆
- **所属**：[[D4-可观测性]] / 01-Event-Span-Trace模型
- **依赖**：[[02-为什么三层都要有]]
- **后续**：[[04-事件与状态变更的关系]]

---

## 0. 这个问题在问什么

「为什么不自己定义字段」—— 因为生态。

## 1. 核心框架

```
OTel 核心字段（对齐）

  trace_id / span_id    唯一标识与父子关系
  name                  操作名（如 llm.call / tool.call）
  start_time / end_time 耗时
  status                 OK / ERROR
  attributes            key-value（model / tool / tokens）

自定义扩展：agent.* 前缀（agent.step / agent.tool_name）
```

## 2. 最小模板

```python
def span(name, start, end, status="OK", **attrs):
    return {"name": name, "start": start, "end": end, "status": status,
            "attributes": attrs, "trace_id": "T1", "span_id": f"S{start}"}

s = span("llm.call", 0, 1200, model="x", tokens=800)
print(s["name"], s["attributes"])
assert s["status"] == "OK" and s["attributes"]["tokens"] == 800
```

## 3. 变体与权衡

| 做法 | 适用 | 代价 | 何时不用 |
|---|---|---|---|
| 全自造 | — | 接不了生态 | 不要 |
| 对齐 OTel + 扩展 | 生产 | 要映射 | — |

**选择判据**：**核心对齐 OTel，扩展用前缀。**

## 4. 坑与边界

- ⚠️ **完全自造** —— 工具接不上。
- ⚠️ **扩展不加前缀** —— 与标准冲突。

## 5. 面试问答

**Q：可观测性字段要不要对齐标准？**

**A**：要对齐 OpenTelemetry 语义约定（trace_id/span_id/name/时间/status/attributes）；自定义用前缀。对齐的收益是能接生态工具。

> **追问**：对齐 OTel 有什么好处？
> **答**：复用后端（Jaeger 等）与标准查询 —— 不用自建一套。

## 6. 关联卡片

- [[02-为什么三层都要有]]
- [[04-事件与状态变更的关系]]
- 深潜：[[D4-可观测性]]（平台选型）

## 待补 TODO

- [ ] 补 OTel 具体字段表
- [ ] 补扩展字段清单
