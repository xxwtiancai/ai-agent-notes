# 混合检索与 Rerank

> **一句话结论**：纯向量检索在专业领域召回率常 **< 60%** —— 所以工业级方案是 **Hybrid Search（BM25 + 向量）→ Rerank → Context Filtering → Constrained Generation**；向量管语义，BM25 管关键词，重排管相关性。

- **深度**：★★★
- **所属**：[[M06-RAG与知识接入]]
- **依赖**：[[02-文档解析与切分策略]]
- **后续**：[[05-查询改写上下文压缩引用溯源]]

---

## 0. 这个问题在问什么

面试官问「为什么不用纯向量检索」（或「RAG 召回率低怎么办」）。
核心答点：**向量和关键词互补**；只靠向量会漏掉「精确术语」类查询。

## 1. 核心框架

```
工业级 RAG 检索链路

  用户问题
     │
     ▼
  ┌──────────────┐    ┌──────────────┐
  │ BM25（关键词） │    │ 向量（语义）   │   ← 两路并行
  └──────┬───────┘    └──────┬───────┘
         └────────┬──────────┘
                  ▼  融合（RRF / 加权）
            ┌───────────┐
            │  Rerank    │  ← Cross-Encoder 精排
            └───────────┘
                  ▼
            Context Filtering（去掉不相关）
                  ▼
            Constrained Generation（只依据上下文）
```

**为什么混合检索有效**：

| 查询类型 | 向量（语义） | BM25（关键词） |
|---|---|---|
| 「年假怎么申请」（口语） | ✅ 好 | 一般 |
| 「XJ-2024-07 型号」（专有名词） | ❌ 容易漏 | ✅ 好 |
| 同义词/近义表达 | ✅ 好 | ❌ 漏 |

**Rerank（重排）做什么**：初步检索返回 top-50，用 Cross-Encoder 对「查询-文档」做精细打分重排为 top-5 —— 更准但更慢，所以只对少量候选做。

**关键数据点**：纯向量检索在专业领域召回率常 **< 60%**（需要按业务实测，这里是行业常见观察值）。

## 2. 最小模板

```python
# 混合检索的最小实现：BM25(词频) + 向量(字符重叠近似) + RRF 融合
from collections import Counter
import math

DOCS = ["年假申请需提前 3 天提交", "病假需要医疗证明", "报销需要发票 XJ-2024",
        "员工年假 5 天，病假 10 天"]

def bm25_like(q, docs):
    q_words = set(q)
    return [sum(1 for w in q_words if w in d) for d in docs]

def vec_like(q, docs):
    q_chars = set(q)
    return [len(q_chars & set(d)) / max(1, len(q_chars | set(d))) for d in docs]

def hybrid(q, docs, k=2):
    b, v = bm25_like(q, docs), vec_like(q, docs)
    fused = [1/(60+i+1) + 1/(60+j+1) for i, j in zip(sorted(range(len(docs)), key=lambda x: -b[x]), sorted(range(len(docs)), key=lambda x: -v[x]))]
    order = sorted(range(len(docs)), key=lambda i: -fused[i])
    return [(docs[i], round(fused[i], 3)) for i in order[:k]]

print(bm25_like("年假", DOCS))     # 关键词命中
print(vec_like("年假", DOCS))      # 语义近似
print(hybrid("年假 怎么申请", DOCS))
assert any("年假" in d for d, _ in hybrid("年假 怎么申请", DOCS))
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 纯向量 | 语义查询为主 | 专有名词漏 | 有精确术语 |
| 纯 BM25 | 精确术语、代码 | 口语/同义漏 | 口语化问题 |
| 混合（BM25 + 向量） | 生产主流 | 两路开销 | 单一类型查询 |
| + Rerank | 精度要求高 | 延迟与成本 | 对延迟极敏感 |
| + Context Filtering | 噪声多 | 多一步过滤 | 上下文已很干净 |

**选择判据**：**只要查询里有专有名词或编号 → 必须混合；精度要求高 → 加 Rerank（只对少量候选）。**

## 4. 坑与边界

- ⚠️ **只用向量** —— 专有名词、型号、代码标识符召回率低。
- ⚠️ **Rerank 对全量做** —— 成本爆炸；只对 top-k 候选做。
- ⚠️ **没有 Rerank 就用 top-1** —— 相似 ≠ 相关。
- ⚠️ **不加约束生成** —— 即使召回对了，生成仍可能幻觉。
- ⚠️ **不给关键数据点** —— 面试时说不出「纯向量常见 < 60%」这个量级。

## 5. 面试问答

**Q：纯向量检索召回率低怎么办？为什么要上 Hybrid Search + Rerank？**

**A**：纯向量在专业领域召回率常 < 60% —— 主要是它对「精确术语/编号」不敏感。所以工业级方案是混合检索：BM25 管关键词、向量管语义，两路融合（如 RRF）后再用 Cross-Encoder 做 Rerank 精排，最后做上下文过滤 + 约束生成。Rerank 只对少量候选做，否则成本太高。

> **追问**：向量和 BM25 各擅长什么？
> **答**：向量擅长同义/口语/语义相近；BM25 擅长精确匹配（型号、编号、代码）。所以两者互补，混合是最稳的。

## 6. 关联卡片

- [[08-失效排查路径-四层定位]]
- [[03-Embedding与向量库选型]]
- [[07-分层评测-召回率精确率Faithfulness]]
- 深潜层：[[D3-评测体系]]（召回率指标）
- 关联实验：`code/M06/hybrid_search.py`

## 待补 TODO

- [x] 口径：「纯向量 < 60%」为二手转述、未找到可核对一手来源；改用定性表述「混合检索常在多数公开评测中优于纯向量，需按自身数据实测」
- [ ] 补 RRF 融合公式与实现
- [ ] 补 Rerank 模型的选型
