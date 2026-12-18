# 评测选型-自建vs开源vs平台

> **一句话结论**：评测选型 = **先建自己的任务集（50–200 条 hold-out）**，再选执行器：红队选 Promptfoo、RAG 选 Ragas+TruLens、pytest 式回归选 DeepEval、复杂 Agent/安全深度评测选 Inspect；商业平台（LangSmith/Braintrust/Confident AI）只在需要协作与托管报表时上；**任何公开基准只做能力定位，不做上线门禁**。

- **深度**：★
- **所属**：industry / 03-评测框架与基准
- **依赖**：[[01-评测生态全景-框架与基准]]、[[02-hold-out划分与防泄漏]]
- **后续**：[[01-回归门禁设计]]

---

## 0. 这个问题在问什么

「我们评测体系怎么搭？用开源还是买平台？先跑哪个 benchmark？」—— 需要一套从**目标 → 任务集 → 执行器 → 门禁 → 成本**的落地方案，并知道每种选择何时失效。

## 1. 核心框架

```
评测选型五步

① 目标是什么？  选型/对比模型 · 防回归 · RAG 质量 · Agent 任务成功 · 安全红队
      ↓
② 任务集从哪来？ 真实 bad case + 业务关键路径 + 边界/对抗；50–200 条起步，留 hold-out
      ↓
③ 选执行器      配置式(Promptfoo) / pytest(DeepEval) / 管线(Inspect) / 平台托管
      ↓
④ 判分口径      代码断言优先 → 结构化匹配 → LLM judge（校准+抽检）
      ↓
⑤ 门禁与节奏    每次改动跑回归；每周跑深度集；每季重审任务集与污染
```

**三种落地形态对比**

| 形态 | 组成 | 优势 | 代价 | 何时不用 |
|---|---|---|---|---|
| 纯自建脚本 | 自己写执行器 + 评分器 + CSV/DB | 100% 贴合业务、无依赖、成本最低 | 并发/重试/日志/对比报表全自己写，容易失控 | 任务 > 50 条或多人协作 |
| 开源自建栈（推荐起步） | Promptfoo/DeepEval/Inspect + 自建任务集 + OTel/日志 | 免费、可私有化、可进 CI、社区维护 | 需 1 人负责维护与指标口径 | 需要现成团队协作/审批流 |
| 商业评测/可观测平台 | LangSmith、Braintrust、Confident AI、Langfuse Cloud | 报表、协作、对比、标注队列开箱 | 数据出域、按量计费、锁定 | 合规敏感或预算有限 |

**按目标的执行器选择**

| 目标 | 首选 | 备选 | 不建议 |
|---|---|---|---|
| 安全/注入红队 | Promptfoo（red team） | Garak、PyRIT（见 09 赛道） | Inspect（可做但偏能力评测） |
| RAG 质量 | Ragas + 自建集 | TruLens、DeepEval | 只跑 MMLU/SWE-bench |
| 提示词/模型对比 | Promptfoo | DeepEval | 商业平台先绑死 |
| Agent 回归（CI） | DeepEval（pytest） | Promptfoo | 纯人工抽检 |
| 复杂 Agent / 工具 / 沙箱深度评测 | Inspect AI | 自研 + SWE-bench 式 harness | 只测最终答案 |
| 模型能力参考 | lm-eval / EvalScope | HELM | 作为产品验收 |
| 编码 Agent 参考 | SWE-bench / Terminal-Bench | 内部仓库任务集 | 拿榜单分数替代回归 |

## 2. 最小模板

```python
def choose_eval_stack(*, goal: str, team_size: int = 3,
                      can_send_data_out: bool = True,
                      needs_ci: bool = True) -> dict:
    """
    goal: prompt | rag | agent | safety | model
    返回 {"runner": ..., "platform": ..., "sources": [...]}
    """
    runners = {
        "prompt":  "promptfoo（配置式 + 模型对比）",
        "rag":     "ragas（指标）+ deepeval（回归断言）",
        "agent":   "deepeval（CI）+ inspect（深度轨迹/工具评测）",
        "safety":  "promptfoo red team（+ garak/pyrit 见 09 赛道）",
        "model":   "lm-evaluation-harness（或 EvalScope 中文/多模态）",
    }
    platform = "自建任务集 + OTel 日志"
    if team_size >= 8 and can_send_data_out:
        platform = "可选商业平台（LangSmith/Braintrust/Confident AI）做报表协作"
    if not can_send_data_out:
        platform = "全自托管（任务集在仓库 + 开源执行器 + 自托管后端）"
    return {"runner": runners[goal], "platform": platform, "needs_ci": needs_ci,
            "dataset": "50–200 条自建 hold-out（含边界与已知失败）"}


r = choose_eval_stack(goal="agent", team_size=3)
assert "deepeval" in r["runner"] and "inspect" in r["runner"]
assert choose_eval_stack(goal="safety")["runner"].startswith("promptfoo")
assert "自托管" in choose_eval_stack(goal="rag", can_send_data_out=False)["platform"]
assert "商业平台" in choose_eval_stack(goal="prompt", team_size=10)["platform"]
assert choose_eval_stack(goal="rag", team_size=10, can_send_data_out=False)["platform"].startswith("全自托管")
print(r)
```

## 3. 变体与权衡

| 阶段 | 建议组合 | 为什么 | 何时不用 |
|---|---|---|---|
| 0→1 起步 | 自建 50 条集 + DeepEval 或 Promptfoo + 代码断言 | 一周可跑，先有尺子 | 盲目上商业平台 |
| 有 CI 后 | 同一任务集做回归门禁 + 失败样本回流 | 防退化；成本可控 | 只跑 benchmark 榜单 |
| 准备上线 | hold-out 盲测 + 轨迹指标 + 线上影子流量（D3） | 离线≠线上 | 让 LLM judge 单独决定上线 |
| 红队/合规 | Promptfoo red team + Garak/PyRIT；每年第三方评估 | 覆盖注入、越权、数据泄露 | 认为「模型自带安全」就够 |
| 跨模型选型 | lm-eval / EvalScope 粗筛 → 业务集终选 | 榜简单筛、业务定胜负 | 只用 lm-eval 分数定采购 |

## 4. 坑与边界

- **没有任务集就买平台**：平台给你报表，不给你「正确答案」；先有 50 条业务用例与判定标准。
- **评测集泄漏**：dev 集写进 prompt、训练数据或 RAG 库后分数虚高；必须留 hold-out 并定期换新。
- **LLM judge 未校准**：会偏长、偏某位置；用人工标注 30–50 条做一致率检查，能代码判就代码判（D3 [[01-代码评分器优先原则]]）。
- **只看平均值**：要看失败簇与轨迹（步数、工具错误、无效循环），平均值掩盖长尾（D3 错误分析）。
- **成本失控**：一次全量 Agent 评测可能几百次 LLM + 沙箱；设采样、并发、缓存与预算上限。
- **基准口径**：SWE-bench 有 Verified 子集与不同 harness；τ-bench 看 pass^k 而非只 pass@1；OSWorld 依赖镜像与执行环境——引用时必须写清版本与设置。
- **状态**：Promptfoo 被收购仍 MIT（2026-03）；AgentOps 推送停在 2026-06；导入前查仓库活跃度。

## 5. 面试问答

**Q1：预算有限，怎么搭第一版评测体系？**
A：先建 50 条 hold-out 任务集（正常路径 + 边界 + 已知失败），用 DeepEval（pytest 风格）或 Promptfoo，评分以代码断言为主、LLM judge 只做语义维度并抽检。跑通回归门禁后再考虑平台或深度评测（Inspect）。总成本主要是人力，不是工具费。
- 追问：怎么证明评测集有效？→ 注入已知坏改动与好改动，看它能否区分（判别力检查）；定期加线上 bad case 并保留盲集。

**Q2：什么时候值得从开源切换到商业平台？**
A：当多人协作、非工程同学要看报表、需要标注队列与实验对比、或者已有合规云合同；且能接受数据出域与按量计费。切换前确保任务集与评分器可导出，避免被平台格式锁死。
- 追问：切换的风险？→ 指标口径漂移（同名指标定义不同）、历史分数不可比、数据无法迁移。

**Q3：评测和可观测是一套还是两套？**
A：原则同一套数据来源：线上 trace（可观测）→ bad case 回流 → 评测集；执行器可以分开（评测用 Promptfoo/DeepEval/Inspect，观测用 Langfuse/Opik）。关键是 trace 格式走 OTel、样例能导出，避免数据孤岛。
- 追问：评测结果如何进入上线决策？→ 硬门禁（安全/越权 0 容忍）+ 软门禁（任务成功率不下降超过容忍度）+ 人工评审高风险变更。

## 6. 关联卡片

- 原理：[[02-hold-out划分与防泄漏]]、[[01-回归门禁设计]]、[[01-评测集三原则-正常边界已知失败]]、[[01-代码评分器优先原则]]、[[03-LLM-as-judge的适用边界]]
- 同层：[[01-评测生态全景-框架与基准]]、[[02-可观测选型-OpenTelemetry为轴]]、[[02-护栏选型-分层防御怎么落地]]
- 落地：[[08-编码Agent的评测-SWE-bench类]]

## 待补 TODO

- [ ] 补一套最小可运行的「任务集 + 评分器 + CI」模板
- [ ] 补 Inspect AI 与 Promptfoo 在 Agent 轨迹评测上的可复现对比
- [ ] 补商业平台（LangSmith/Braintrust/Confident AI）2026 价格与数据驻留（待核实）
