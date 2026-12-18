# 编码Agent的评测-SWE-bench类

> **一句话结论**：编码 Agent 的评测**以「跑测试判卷」为主** —— SWE-bench 的做法是：给真实 issue + 仓库，Agent 出 patch，**用仓库自带单元测试判定**（`FAIL_TO_PASS` 由挂变过 + `PASS_TO_PASS` 不回归）；**注意已知问题**（数据污染 / 判卷缺陷 / 只测改对不测过程），**自建评测**要贴自己仓库、有回归集、可复现。

- **深度**：★★
- **所属**：[[D10-垂直Agent深潜]] / 01-编码Agent
- **依赖**：[[07-多文件改动的顺序与回滚]]
- **后续**：[[09-人机协作的介入时机]]

---

## 0. 这个问题在问什么

「编码 Agent 怎么评？SWE-bench 怎么判卷？」—— 要**判卷设计 + 已知问题 + 自建要点**，不是抄榜单。

## 1. 核心框架

```
SWE-bench 类评测的判卷设计

  输入：真实 issue 描述 + 仓库快照（固定 commit）
  输出：patch（代码改动）
  判卷：在仓库里应用 patch → 跑测试
        · FAIL_TO_PASS  原本挂、现在过  → 说明修对了
        · PASS_TO_PASS  原本过、现在仍过 → 说明没改坏
  两者都满足才算通过（一个任务 = 全对）
```

**判卷指标表**

| 指标 | 含义 | 注意 |
|---|---|---|
| 解决率 | 通过任务数 / 总任务 | 需固定 commit 与依赖环境 |
| FAIL_TO_PASS 通过 | 目标测试从挂到过 | 看是否真的改了行为 |
| PASS_TO_PASS 不回归 | 原有测试仍过 | 看是否改坏 |
| 补丁可应用率 | patch 能 apply 上 | 应用失败算失败 |

**已知问题**（写评测时要避开）

| 问题 | 说明 | 对应对策 |
|---|---|---|
| 数据污染 | 训练数据可能见过题 | 用新题 / 私有仓库；标注污染风险 |
| 判卷缺陷 | 测试不充分 / 只测表面 | 看测试集质量；加人工抽检 |
| 只看结果不看过程 | 绕路通过（硬编码）也算对 | 看代码审查 / 限制改测试 |
| 环境漂移 | 依赖版本变导致误判 | 镜像固定 / 锁版本 |
| 榜单不可比 | 条件差异（提示、工具、预算） | 报条件；自建基线 |

## 2. 最小模板

```python
def judge_patch(fail_to_pass: dict[str, bool], pass_to_pass: dict[str, bool],
                applied: bool) -> dict:
    if not applied:
        return {"resolved": False, "reason": "patch_apply_failed"}
    f2p_ok = all(fail_to_pass.values()) and bool(fail_to_pass)
    p2p_ok = all(pass_to_pass.values())
    return {"resolved": f2p_ok and p2p_ok,
            "f2p": f2p_ok, "p2p": p2p_ok}

r = judge_patch({"test_fix": True}, {"test_other": True}, applied=True)
assert r["resolved"] is True
assert judge_patch({"test_fix": False}, {"test_other": True}, True)["resolved"] is False
assert judge_patch({"test_fix": True}, {"test_other": False}, True)["resolved"] is False
assert judge_patch({"test_fix": True}, {"test_other": True}, False)["reason"] == "patch_apply_failed"

def pass_rate(results: list[bool]) -> float:
    return round(sum(results) / len(results), 3) if results else 0.0

assert pass_rate([True, True, False, True]) == 0.75
print(r, pass_rate([True, False]))
```

## 3. 变体与权衡

| 评测方式 | 保真 | 成本 | 何时用 |
|---|---|---|---|
| 单元测试判卷（SWE-bench 式） | 高（可自动） | 中 | 推荐 |
| 人工评审 | 最高 | 高 | 补充 / 高价值 |
| LLM 评审（judge） | 中 | 低 | 快速筛选 |
| 只看通过率不看出回归 | 低 | 低 | 不推荐 |

**选择判据**：**「判卷的测试，是用户真正在意的行为吗？」** —— 只测自己写的测试会过拟合；要包含回归集。

## 4. 坑与边界

- ⚠️ **抄榜单分数** —— 施工图常见错误；要讲判卷设计 + 已知问题 + 自建。
- ⚠️ **忽略 PASS_TO_PASS** —— 只测目标测试会掩盖回归。
- ⚠️ **数据污染** —— 公开题进训练；自建要私有题。
- ⚠️ **环境不固定** —— 同一题不同环境结果不同。
- **边界**：评测框架与分数统计归 D3；本卡是**编码场景的评测要点**。

## 5. 面试问答

**Q：编码 Agent 怎么评测？SWE-bench 这类评测怎么做？**

**A**：SWE-bench 类是「给真实 issue + 仓库快照，Agent 出 patch，用仓库自带测试判卷」：看 FAIL_TO_PASS（原本挂的目标测试现在过）且 PASS_TO_PASS（原有测试不回归）都满足才算解决；patch 应用失败也算失败。已知问题要避开：数据污染（用私有题 / 新题）、判卷测试不充分、只看结果不改测试（要限改测试）、环境漂移（固定镜像）。自建评测要贴近自己的仓库、带回归集、可复现，报结果要写清条件（模型、工具、预算）。

> **追问**：为什么不能只看解决率？
> **A**：因为解决率依赖题集与判卷测试 —— 题目污染、测试过弱、条件不同都会让分数虚高；要同时看补丁可应用率、回归（PASS_TO_PASS）与人工抽检，且标注条件。

## 6. 关联卡片

- [[04-测试验证与自我修复循环]]
- [[07-多文件改动的顺序与回滚]]
- [[09-人机协作的介入时机]]

## 待补 TODO

- [ ] 补 SWE-bench 论文出处与判卷字段（标来源与日期）
- [ ] 补自建评测集的构建要点（题源 / 回归集）
