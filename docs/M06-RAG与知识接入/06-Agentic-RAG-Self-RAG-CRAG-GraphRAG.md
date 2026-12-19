# Agentic RAG、Self-RAG、CRAG、GraphRAG

> **一句话结论**：四种「高级 RAG」各解决一个具体问题 —— **Agentic RAG** 让 Agent 自己决定要不要检索、查几轮；**Self-RAG** 让模型自评检索结果；**CRAG** 加一个检索质量评估器并纠正；**GraphRAG** 用图结构解决「多跳/全局总结」类问题。

- **深度**：◆
- **所属**：[[M06-RAG与知识接入]]
- **依赖**：[[05-查询改写上下文压缩引用溯源]]
- **后续**：[[07-分层评测-召回率精确率Faithfulness]]

---

## 0. 这个问题在问什么

面试官问「了解 Agentic RAG 吗」「什么时候用 GraphRAG」（进阶题）。
要点：**别只背名字** —— 要能说出「它解决基础 RAG 的哪个具体问题、代价是什么」。

## 1. 核心框架

```
四种变体各解决什么

  ① Agentic RAG    基础 RAG 是「一次检索 → 一次生成」；
                    它改成「Agent 自己决定查不查、查几轮、换不换查询」
                    → 解决：多跳问题、要不要检索的判断

  ② Self-RAG       模型自己判断「检索结果相关吗 / 需要再查吗」
                    → 解决：乱检索、拿无关资料硬答

  ③ CRAG           加一个「检索质量评估器」，质量差就触发纠正（重查 / 退化为无检索）
                    → 解决：检索结果质量不稳定

  ④ GraphRAG       把文档建成知识图谱（实体+关系+社区摘要）
                    → 解决：多跳关系、全局总结类问题（"整个数据集的主题是什么"）
```

**对照表**：

| 变体 | 解决什么 | 代价 | 何时不用 |
|---|---|---|---|
| Agentic RAG | 多跳、要不要检索 | 多轮成本、复杂度 | 单跳简单问答 |
| Self-RAG | 检索相关性自评 | 多一次判断 | 检索已经很准 |
| CRAG | 检索质量不稳 | 要多一个评估器 | 检索质量稳定 |
| GraphRAG | 多跳关系、全局总结 | 构图成本高、更新贵 | 普通事实问答 |

**要点**：

1. **四种都增加复杂度** —— 不要为了「高级」而用；先确认基础 RAG 卡在哪。
2. **GraphRAG 贵在「构图与更新」** —— 文档一变就要重构；只适合关系密集/全局总结场景。
3. **Self-RAG / CRAG 的核心是「能判断检索质量」** —— 这本身要做评测。

## 2. 最小模板

```python
# 用一个开关模拟四种变体的「额外决策点」
def agentic_rag(question, should_retrieve, retrieve, answer):
    """Agentic：先判断要不要检索，再决定查几轮"""
    if not should_retrieve(question):
        return answer(question, [])
    docs = retrieve(question)
    if not docs:
        return answer(question, [])
    return answer(question, docs)

def self_rag(question, retrieve, grade, answer):
    """Self-RAG：检索后自评相关性，不相关就不硬答"""
    docs = retrieve(question)
    good = [d for d in docs if grade(d, question) >= 0.6]
    return answer(question, good) if good else "无法确定（检索无相关内容）"

print(agentic_rag("你好", lambda q: False, lambda q: [], lambda q, d: "不需要检索"))
print(self_rag("年假几天", lambda q: ["年假 5 天", "天气晴"], lambda d, q: 0.9 if "年假" in d else 0.1,
               lambda q, d: f"根据 {d}"))
assert agentic_rag("你好", lambda q: False, lambda q: [], lambda q, d: "不需要检索") == "不需要检索"
kept = self_rag("年假几天", lambda q: ["年假 5 天", "天气晴"], lambda d, q: 0.9 if "年假" in d else 0.1,
                lambda q, d: f"根据 {d}")
assert "年假 5 天" in kept and "天气晴" not in kept       # 自评低相关的片段被过滤
assert self_rag("x", lambda q: ["a"], lambda d, q: 0.1, lambda q, d: "答") == "无法确定（检索无相关内容）"
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 基础 RAG | 单跳事实问答 | 简单 | 多跳/全局 |
| Agentic RAG | 多跳、条件检索 | 多轮 | 简单问答 |
| Self-RAG / CRAG | 检索质量不稳 | 多一次判断/评估 | 检索稳定 |
| GraphRAG | 关系密集、全局总结 | 构图成本 | 普通问答 |

**选择判据**：**基础 RAG 够用就别上高级版**；确定卡在「多跳」上 GraphRAG 或 Agentic；卡在「检索质量」上 Self-RAG/CRAG。

## 4. 坑与边界

- ⚠️ **只背名字不说解决什么问题** —— 面试官会追问。
- ⚠️ **为高级而高级** —— 增加复杂度和成本。
- ⚠️ **GraphRAG 忽略更新成本** —— 文档变了要重构图。
- ⚠️ **Self-RAG 没有评测** —— 「自评」本身可能不准。

## 5. 面试问答

**Q：什么时候用 GraphRAG？它解决了向量检索的什么问题？**

**A**：GraphRAG 把文档建成知识图谱（实体+关系+社区摘要）。它解决的是向量检索在「多跳关系」（A 的负责人是谁的上级）和「全局总结」（整个数据集的主题是什么）这两类问题上的弱项 —— 向量检索擅长找相似片段，不擅长跨实体推理和全局归纳。代价是构图成本高、更新贵，所以只在关系密集或需要全局总结的场景用。

> **追问**：Agentic RAG 和普通 RAG 的区别？
> **答**：普通 RAG 是「一次检索 → 一次生成」的固定流程；Agentic RAG 让 Agent 自己决定「要不要检索、查几轮、换不换查询」，更像一个会思考的检索者。代价是多轮成本。

## 6. 关联卡片

- [[05-查询改写上下文压缩引用溯源]]
- [[01-RAG全链路与三种知识方案取舍]]
- 深潜层：[[D5-上下文工程]]（JIT 检索）
- 深潜层：[[D8-多智能体系统]]（Agentic 编排）

## 待补 TODO

- [ ] 补 GraphRAG 论文要点（arXiv:2404.16130）
- [ ] 补 Self-RAG 论文的机制
- [ ] 补 CRAG 的评估器设计
