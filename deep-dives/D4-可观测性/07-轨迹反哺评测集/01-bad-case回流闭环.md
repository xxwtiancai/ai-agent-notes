# bad case 回流闭环

> **一句话结论**：闭环 = **线上失败 → 采集 → 筛选 → 脱敏 → 转用例 → 入集 → 回归**；它是**评测集持续生长**的来源，也是「修了又犯」的防线；**入 dev 不入 hold-out**。

- **深度**：★★★
- **所属**：[[D4-可观测性]] / 07-轨迹反哺评测集
- **依赖**：[[05-越权尝试告警]]
- **后续**：[[02-从轨迹生成评测用例]]

---

## 0. 这个问题在问什么

「线上 bad case 怎么变成评测用例」—— 闭环。

## 1. 核心框架

```
闭环（七步）

  线上失败 → 采集（trace）→ 筛选（代表性/可复现/可判定/不重复）
          → 脱敏 → 转用例（带判定标准）→ 入集（dev，不进 hold-out）→ 回归

关键：可复现（能重放）+ 可判定（有标准）—— 不可复现/不可判定的不入集
```

## 2. 最小模板

```python
def close_loop(badcase):
    if not badcase.get("reproducible") or not badcase.get("judge"):
        return None                                  # 不入集
    return {"q": badcase["input"], "expect": badcase["expect"],
            "type": "fail", "judge": badcase["judge"], "source": badcase["trace_id"]}

bc = {"input": "年假几天", "expect": "5 天", "judge": "contains",
      "reproducible": True, "trace_id": "T1"}
print(close_loop(bc))
assert close_loop(bc)["type"] == "fail" and close_loop({"input": "x"}) is None
```

## 3. 变体与权衡

| 步骤 | 要点 | 代价 | 何时不用 |
|---|---|---|---|
| 筛选 | 四标准 | 要人工 | — |
| 脱敏 | 见 D6 | 要规则 | — |
| 入集 | 进 dev | 要版本 | — |

**选择判据**：**可复现 + 可判定才入集；进 dev 不进 hold-out。**

## 4. 坑与边界

- ⚠️ **不可复现的也入集** —— 跑不稳。
- ⚠️ **入 hold-out** —— 污染。
- ⚠️ **不脱敏** —— 隐私。

## 5. 面试问答

**Q：bad case 回流闭环怎么做？**

**A**：线上失败 → 采集 → 筛选（代表性/可复现/可判定/不重复）→ 脱敏 → 转用例（带判定标准）→ 入集（dev）→ 回归。不可复现/不可判定的不入集；进 dev 不进 hold-out。

> **追问**：为什么进 dev 不进 hold-out？
> **答**：回流用例会被用来调优 —— 进 hold-out 就污染验收集。

## 6. 关联卡片

- [[05-越权尝试告警]]
- [[02-从轨迹生成评测用例]]
- 入门版：[[03-用户反馈如何回流]]

## 待补 TODO

- [ ] 补筛选标准细则
- [ ] 补版本管理
