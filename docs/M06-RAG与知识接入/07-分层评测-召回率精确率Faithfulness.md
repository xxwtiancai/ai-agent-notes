# 分层评测：召回率、精确率、Faithfulness

> **一句话结论**：RAG 要分层评测 —— **检索层**看召回率@K / 精确率@K，**生成层**看 Faithfulness（是否忠于上下文）；没有基线就没法谈优化。

- **深度**：★★
- **所属**：[[M06-RAG与知识接入]]
- **依赖**：[[06-Agentic-RAG-Self-RAG-CRAG-GraphRAG]]
- **后续**：[[08-失效排查路径-四层定位]]

---

## 0. 这个问题在问什么

面试官问「RAG 怎么评测」时，想听的是**分层**（检索 vs 生成）而不是一个笼统的「准确率」。
只测最终答案好坏，分不清是「没检到」还是「检到了没答对」。

## 1. 核心框架

```
RAG 的两层评测

  层一：检索（有没有找到对的）
    召回率@K = 命中相关文档 / 全部相关文档
    精确率@K = 命中相关 / top-K 返回条数

  层二：生成（有没有按找到的答）
    Faithfulness = 答案里的陈述，有多少能在上下文中找到支持
    （RAGAS 的 Context Recall / Faithfulness 是常用口径）
```

**评测集怎么建**：每条 = 问题 + 标准答案 + 相关文档 ID（做检索层评测必须标）。

**要点**：

1. **必须分层**：检索层低 → 修检索；检索层高、生成层低 → 修 prompt/生成。
2. **召回率@K 是最先要的指标** —— 它决定整个 RAG 的天花板。
3. **Faithfulness 与「答案对不对」分开** —— 忠实于上下文不等于答案正确（上下文本身可能错）。
4. **基线**：先跑一遍基线，再改，才知道有没有变好。

## 2. 最小模板

```python
# 分层评测：召回率@K + 精确率@K + Faithfulness（用简单子串模拟）
def recall_at_k(retrieved_ids, relevant_ids, k):
    top = retrieved_ids[:k]
    return len(set(top) & set(relevant_ids)) / max(1, len(relevant_ids))

def precision_at_k(retrieved_ids, relevant_ids, k):
    top = retrieved_ids[:k]
    return len(set(top) & set(relevant_ids)) / max(1, k)

def faithfulness(answer, context):
    """答案中的要点有多少出现在上下文里（简化版）"""
    claims = [c for c in answer.replace("。", "。\n").splitlines() if c.strip()]
    return sum(1 for c in claims if any(w in context for w in c[:8])) / max(1, len(claims))

print("召回率@3:", recall_at_k(["d1", "d2", "d3"], ["d1", "d4"], 3))   # 0.5
print("精确率@3:", precision_at_k(["d1", "d2", "d3"], ["d1", "d4"], 3))
print("Faithfulness:", faithfulness("年假 5 天。病假 10 天。", "年假 5 天"))
assert recall_at_k(["d1", "d2", "d3"], ["d1", "d4"], 3) == 0.5
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 只看最终答案 | 快速看 | 分不清检索/生成 | 任何正式评测 |
| 检索层指标（召回/精确@K） | 必做 | 要标 relevant_ids | — |
| Faithfulness | 生成层必做 | 要判断支持与否 | — |
| 端到端 LLM-judge | 整体质量 | 贵、有偏 | 已有分层指标时 |
| 人工评测 | 校准 | 慢 | 高频 |

**选择判据**：**先测检索层（召回率@K），再测生成层（Faithfulness），最后才看端到端。**

## 4. 坑与边界

- ⚠️ **只测最终答案** —— 分不清哪层出问题。
- ⚠️ **评测集不标相关文档** —— 算不了召回率。
- ⚠️ **混淆「忠实」和「正确」** —— 上下文错了，忠实也错。
- ⚠️ **没有基线就优化** —— 玄学。

## 5. 面试问答

**Q：RAG 怎么评测？RAGAS 的 Context Recall / Faithfulness 各测什么？**

**A**：分两层。检索层：召回率@K（相关文档被召回了多少）、精确率@K（top-K 里有多少相关）；生成层：Faithfulness（答案的陈述能否在上下文里找到支持 —— RAGAS 的 Faithfulness 测这个，Context Recall 测检索到的上下文是否覆盖参考答案的要点）。评测集要带「标准答案 + 相关文档 ID」。先跑基线再改。

> **追问**：召回率 0.9 但最终答案还是错，问题在哪？
> **答**：在生成层 —— 检到了但没用对。看 prompt 有没有「只依据上下文」的约束、上下文有没有噪声、有没有要求溯源。

## 6. 关联卡片

- [[04-混合检索与Rerank]]
- [[08-失效排查路径-四层定位]]
- 深潜层：[[D3-评测体系]]（指标定义）

## 待补 TODO

- [ ] 补 RAGAS 指标的官方定义与计算方式（标版本）
- [ ] 补评测集构建示例
- [ ] 补「忠实 vs 正确」的差别示例
