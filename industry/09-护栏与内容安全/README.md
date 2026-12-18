# 09-护栏与内容安全

> **定位**：Agent 的输入/输出安全用什么做：模型护栏（Llama Guard、Granite Guardian、WildGuard、Prompt Guard、ShieldGemma）、规则/流程护栏（NeMo Guardrails、Guardrails AI）、PII（Presidio）、红队扫描（Garak、PyRIT）、托管内容安全 API。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-护栏生态全景-模型与规则引擎.md` ◆
- [x] `02-护栏选型-分层防御怎么落地.md` ★

## 一句话结论

护栏是**多层**不是单点：**模型分类器**（Llama Guard / Granite Guardian / WildGuard / Prompt Guard）判风险类别，**规则与流程引擎**（NeMo Guardrails / Guardrails AI）约束对话与输出结构，**Presidio** 做 PII，**Garak / PyRIT** 做红队；**提示注入不能只靠护栏**，必须叠加权限最小化、工具审批、内容隔离（D6）。托管替代：OpenAI Moderation（免费）、Azure AI Content Safety、AWS Bedrock Guardrails。

## 本赛道要能回答的三问

1. 谁在做：Meta（PurpleLlama/Llama Guard/Prompt Guard）、NVIDIA（NeMo Guardrails、Garak）、Guardrails AI、Microsoft（Presidio、PyRIT）、IBM（Granite Guardian）、AllenAI（WildGuard）、Google（ShieldGemma）；云厂商：OpenAI、Azure、AWS。
2. 各方案优势：Llama Guard 的输入/输出多类别分类器、Granite Guardian 的 Apache-2.0 与风险维度、WildGuard 的开放对抗集、Presidio 的 PII 实体识别、NeMo 的对话流程约束、Garak 的扫描覆盖、PyRIT 的自动化红队编排。
3. 怎么选：自托管/云 → 风险类型（毒性/越狱/PII/注入）→ 误杀/漏放容忍度 → 延迟预算 → 许可（Llama 许可 vs Apache-2.0）→ 红队与回归。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 许可证与状态截至 2026-12-18

## 关联

- 原理卡：D6 [[07-分层防御体系]]、[[02-间接注入为什么最危险]]、[[06-安全威胁模型-直接与间接提示注入]]、[[01-红队用例集设计]]
