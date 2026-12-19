# JIT 检索的调度位置

> **一句话结论**：JIT 检索的**触发位置在循环里**（不是前置），由「模型请求 / 关键词命中 / 轮次」触发；**检索算法归 D6/D5，调度归 D2**；每轮最多检索 N 次，避免「查个不停」。

- **深度**：◆
- **所属**：[[D2-Harness工程]] / 03-上下文调度
- **依赖**：[[04-大结果卸载与引用]]
- **后续**：[[01-状态定义与状态机]]

---

## 0. 这个问题在问什么

「什么时候去检索」—— 前置检索一次性塞 vs 循环里按需查（JIT）。

## 1. 核心框架

```
JIT 的三个触发点（都在循环里）

  ① 模型显式请求    模型说「我需要查 X」→ 调检索工具
  ② 关键词命中      输入/观察里出现「查/找/是什么」等意图词
  ③ 轮次节奏        每 N 轮做一次轻量补充检索

调度约束：每轮最多检索 K 次；有检索预算；去重（同一 query 不重复查）
```

## 2. 最小模板

```python
class JITScheduler:
    def __init__(self, max_per_turn=2): self.max_per_turn, self.cache, self.count = max_per_turn, {}, {}

    def maybe_retrieve(self, query, round_no, model_requested=False, keyword=False):
        if round_no > 1 and not (model_requested or keyword):
            return None                          # 非触发轮次不查
        if query in self.cache: return self.cache[query]   # 去重
        self.count[query] = self.count.get(query, 0) + 1          # 记账：同一 query 的检索次数（用于限流/去重统计）
        out = f"检索结果({query})"; self.cache[query] = out
        return out

s = JITScheduler()
print(s.maybe_retrieve("年假", 1, model_requested=True))
assert s.maybe_retrieve("年假", 3) is None
```

## 3. 变体与权衡

| 触发 | 适用 | 代价 | 何时不用 |
|---|---|---|---|
| 模型显式请求 | 主流 | 依赖模型会问 | — |
| 关键词命中 | 补充 | 误触发 | — |
| 轮次节奏 | 兜底 | 可能多余 | — |

**选择判据**：**主用「模型请求」，辅以关键词/轮次；要限次数与去重。**

## 4. 坑与边界

- ⚠️ **每轮都检索** —— 成本爆炸。
- ⚠️ **不去重** —— 同 query 反复查。
- ⚠️ **前置全量** —— 反模式（见 D5 07）。

## 5. 面试问答

**Q：JIT 检索在哪触发？**

**A**：在循环里 —— 三种触发：模型显式请求、关键词命中、轮次节奏；每轮限次数 + 去重。检索算法归 D6/D5，调度归 D2。

> **追问**：怎么防「查个不停」？
> **答**：每轮检索次数上限 + 同 query 缓存 + 检索预算（计入总预算）。

## 6. 关联卡片

- [[04-大结果卸载与引用]]
- [[01-状态定义与状态机]]
- 深潜：[[D5-上下文工程]]（JIT 检索）
- 入门版：[[09-JIT检索与渐进式披露]]

## 待补 TODO

- [ ] 补触发词的清单
- [ ] 补检索次数的经验值
