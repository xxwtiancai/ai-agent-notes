# hold-out 划分与防泄漏

> **一句话结论**：评测集要分 **train / dev / hold-out** 三份，**hold-out 永不参与调优**；泄漏的四种途径是（**用例写进 prompt / 用例进记忆 / 用例进训练数据 / 线上回流混入**）—— 泄漏了所有数字都失效。

- **深度**：★★★
- **所属**：[[D3-评测体系]] / 02-评测集构建
- **依赖**：[[01-评测集三原则-正常边界已知失败]]
- **后续**：[[03-规模怎么定]]

---

## 0. 这个问题在问什么

「hold-out 怎么划、怎么防泄漏」—— 这是评测可信度的命门。

## 1. 核心框架

```
三分法

  dev      调提示词/调参用（你能看）
  hold-out 只用于最终验收（调优时不能看）→ 唯一没碰过的数据
  （train 若要做微调用）

泄漏四途径
  ① 用例写进 prompt 示例     → 模型背答案
  ② 用例进记忆                → 召回命中
  ③ 用例进训练数据            → 背答案
  ④ 线上回流把 hold-out 混进来 → 污染
```

**防泄漏**：hold-out 单独目录 + 评测前清空记忆/隔离；记录谁在什么时候看过。

## 2. 最小模板

```python
import random

def split(ds, dev_ratio=0.2):
    random.seed(42); ds = list(ds); random.shuffle(ds)
    n = max(1, int(len(ds) * dev_ratio))
    return {"dev": ds[:n], "holdout": ds[n:]}

ds = [f"case{i}" for i in range(10)]
sp = split(ds)
print(len(sp["dev"]), len(sp["holdout"]))
assert set(sp["dev"]).isdisjoint(set(sp["holdout"]))
assert len(sp["dev"]) + len(sp["holdout"]) == 10
```

## 3. 变体与权衡

| 做法 | 适用 | 代价 | 何时不用 |
|---|---|---|---|
| 全量当 dev | 原型 | 过拟合 | 验收 |
| 三分法 | 生产 | 要留数据 | — |

**选择判据**：**hold-out 是唯一验收依据；调优期间不能看。**

## 4. 坑与边界

- ⚠️ **hold-out 进调优** —— 全部数字失效。
- ⚠️ **评测前不隔离记忆** —— 记忆里有用例。
- ⚠️ **回流混入 hold-out** —— 污染。

## 5. 面试问答

**Q：hold-out 怎么划？怎么防泄漏？**

**A**：三分法 dev / hold-out（微调再加 train）；hold-out 永不参与调优，是唯一验收依据。四途径：写进 prompt、进记忆、进训练、回流混入。防：单独目录 + 评测前隔离/清空 + 记录访问。

> **追问**：为什么要 hold-out？
> **答**：防止「调着调着把测试集调过了」—— 你调的每一轮都在用 dev，hold-out 是你唯一没碰过的。

## 6. 关联卡片

- [[01-评测集三原则-正常边界已知失败]]
- [[04-为什么必须自建hold-out]]
- 入门版：[[02-hold-out划分与防泄漏]]

## 待补 TODO

- [ ] 补泄漏检测方法
- [ ] 补访问记录机制
