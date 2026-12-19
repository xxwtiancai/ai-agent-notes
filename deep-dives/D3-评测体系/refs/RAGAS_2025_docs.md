# RAGAS_2025_docs

> 类型：开源评测库官方文档
> 一手出处：RAGAS 文档（docs.ragas.io，2025 版文档；开源仓库 explodinggradients/ragas）
> 对应卡片：[[03-LLM-as-judge的适用边界]]]]、[[04-用例的判定标准怎么写]]]]；分级：P0
> 精读日期：2026-12-19

## 一句话结论
RAG 专项指标（faithfulness、context precision/recall、answer relevancy）的共同套路是**把一句回答拆成可判定的原子声明/片段，再逐条用 LLM 判"支持还是不支持"**——这个"拆原子再判"的做法可以迁移到通用 Agent 评分器。

## 核心机制
- **faithfulness**：把回答拆成若干 claim，逐条判断是否被检索上下文支持；分数 = 被支持条数 / 总条数 → 度量"幻觉/无依据"。
- **answer relevancy**：由回答反推问题，再看与原问题的相似度（间接度量切题程度）。
- **context precision / recall**：上下文中与参考答案相关的片段排在前面的程度 / 被找回来的比例——用来分别衡量检索排序与召回。
- **数据形态**：数据集列（question / answer / contexts / ground_truth）可脚本化，指标可组合。
- 文档说明指标依赖 LLM 作为评判者，建议给 judge 指定更强模型并做校准。

## 数据与实验
- 各指标在公开数据集上的相关性报告：以文档/论文版本为准，具体数值：**待核实**。
- 局限：LLM judge 的长度偏差、位置偏差会传导到指标；需像本仓 `deep-dives/D9-成本与性能/code/04_semantic_cache.py` 一样做反例校验（换一个数字是否仍判对）。

## 可迁移到工程的结论
- 把"必须包含事实 X / 禁止出现 Y"写成可判定项（D3 `02_metrics.py` 的 must_include/must_not_include 已是确定式版本）。
- "拆原子 + 逐条判"比"整段打一个 1–5 分"稳定得多，也便于定位哪一句无依据。
- 任何 RAG 相关指标都不能替代端到端任务指标：检索指标好 ≠ 任务成功。

## 局限与反驳
- RAGAS 指标衡量"对上下文的忠实度"，不衡量"回答是否真正解决了用户任务"，也不覆盖工具调用与多轮流程。
- 依赖 judge 与 prompt 版本，跨版本分数不可直接比较；建议固定 judge 模型与提示并记录版本号。
