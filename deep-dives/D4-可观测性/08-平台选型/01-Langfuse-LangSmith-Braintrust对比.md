# Langfuse、LangSmith、Braintrust 对比

> **一句话结论**：三者都是「LLM 可观测 + 评测」平台，定位差异：**Langfuse**（开源、可自建、成本友好）、**LangSmith**（LangChain 生态、链路深）、**Braintrust**（评测/实验管理强）；**选型看「要不要自建 + 生态 + 预算」**，**标版本与访问日期**。

- **深度**：★★
- **所属**：[[D4-可观测性]] / 08-平台选型
- **依赖**：[[04-回流节奏与评测集膨胀控制]]
- **后续**：[[02-自建vs平台的取舍维度]]

---

## 0. 这个问题在问什么

「用什么平台做可观测」—— 对比与选型。

## 1. 核心框架

```
对比表（定性，标版本与访问日期）

  Langfuse     开源可自建 · trace/评测/成本 · 成本友好
  LangSmith    LangChain 生态 · 链路追踪深 · 与 LC 集成好
  Braintrust   评测与实验管理强 · 适合做 A/B 与评分

选型：要不要自建（数据合规）· 生态（用不用 LangChain）· 预算
```

## 2. 最小模板

```python
def pick(self_host_required, use_langchain, eval_heavy):
    if self_host_required: return "Langfuse（可自建）"
    if eval_heavy: return "Braintrust（评测强）"
    if use_langchain: return "LangSmith（LangChain 生态）"
    return "Langfuse / 按预算"

print(pick(True, False, False), pick(False, False, True))
assert "Langfuse" in pick(True, False, False)
```

## 3. 变体与权衡

| 平台 | 强项 | 代价 | 何时不用 |
|---|---|---|---|
| Langfuse | 开源/自建 | 要运维 | — |
| LangSmith | LC 生态 | 依赖 LC | 不用 LC |
| Braintrust | 评测/实验 | 偏评测 | 只要 trace |

**选择判据**：**要自建 → Langfuse；重评测 → Braintrust；用 LangChain → LangSmith。**

## 4. 坑与边界

- ⚠️ **抄营销页** —— 要看实测。
- ⚠️ **不标版本与日期** —— 能力会变。
- ⚠️ **只看功能不看运维** —— 自建要人力。

## 5. 面试问答

**Q：可观测平台怎么选？**

**A**：三者定位：Langfuse（开源可自建）、LangSmith（LangChain 生态）、Braintrust（评测/实验强）。选型看：要不要自建、生态、预算；标版本与访问日期。

> **追问**：为什么很多团队选自建？
> **答**：数据合规 + 成本可控 + 可定制。

## 6. 关联卡片

- [[04-回流节奏与评测集膨胀控制]]
- [[02-自建vs平台的取舍维度]]
- 入门版：[[04-可观测性-trace-span轨迹留存回放成本归因]]

## 待补 TODO

- [ ] 补三家官方文档要点（标版本）
- [ ] 补成本对比
