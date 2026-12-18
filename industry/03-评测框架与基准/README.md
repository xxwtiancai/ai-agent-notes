# 03-评测框架与基准

> **定位**：跑评测用什么工具、有哪些公开基准、谁维护、许可与状态如何，以及为什么**公开基准不能当产品验收**。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-评测生态全景-框架与基准.md` ◆
- [x] `02-评测选型-自建vs开源vs平台.md` ★

## 一句话结论

评测工具分三类：**开源执行器**（Promptfoo、DeepEval、Inspect AI、lm-eval、EvalScope）、**评测+可观测平台**（Opik、TruLens、Langfuse 等，多在 04 赛道）、**公开基准**（SWE-bench、τ-bench、OSWorld、BFCL、Terminal-Bench…）。**产品验收永远用自己的任务集**，开源工具只是执行器和记分员，基准只用来定位能力与选型参考。

## 本赛道要能回答的三问

1. 评测领域谁在做：OpenAI（Promptfoo 2026-03 收购、Evals）、Confident AI（DeepEval）、Exploding Gradients（Ragas）、英国 AI 安全研究院（Inspect AI）、EleutherAI（lm-eval）、阿里 ModelScope（EvalScope）、斯坦福（HELM）、OpenAI/普林斯顿（SWE-bench 生态）、Sierra（τ-bench）。
2. 各框架优势：Promptfoo 的红队+CI、DeepEval 的 pytest 风格、Ragas 的 RAG 指标、Inspect 的 agent 工具评测与日志查看器、lm-eval 的标准模型榜、EvalScope 的中文/多模态。
3. 怎么选：从目标（模型 / RAG / Agent / 安全红队）→ CI 形态（pytest / 配置式）→ 是否需要轨迹与沙箱 → 自建还是平台，并保留自建任务集为最终口径。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 所有项目状态/许可证标注「截至 2026-12-18（GitHub API）」

## 关联

- 原理卡：D3 [[01-评测集三原则-正常边界已知失败]]、[[01-代码评分器优先原则]]、[[03-LLM-as-judge的适用边界]]、[[01-公开基准四个系统性陷阱]]
- 同层：[[01-可观测生态全景-追踪平台与标准]]
