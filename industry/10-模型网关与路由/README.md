# 10-模型网关与路由

> **定位**：多模型、多供应商接入的统一层：LiteLLM、Portkey Gateway、Bifrost、Kong AI Gateway、Envoy AI Gateway、one-api/new-api，以及托管网关 OpenRouter / Cloudflare AI Gateway 和路由算法（RouteLLM）。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-AI网关全景-代理网关与路由.md` ◆
- [x] `02-AI网关选型-统一API与成本.md` ★

## 一句话结论

统一接入 100+ 模型、Key 管理、预算限流、失败回退 → **LiteLLM**（MIT + `enterprise/` 目录）是默认起点；要高性能/自托管网关 → **Portkey Gateway**（MIT）或 **Bifrost**（Apache-2.0）；已有 Kong/Envoy 体系 → 用对应 AI 插件；国内生态 → **new-api**（AGPL）或 **one-api**（MIT，较旧）；不想自运维 → **OpenRouter** 等托管。**路由省钱的前提是先把评测与兜底做好**，否则省下的 token 钱赔在质量上。

## 本赛道要能回答的三问

1. 谁在做：BerriAI（LiteLLM）、Portkey、Maxim AI（Bifrost）、Kong、Envoy 生态、QuantumNous（new-api）、OpenRouter、Cloudflare、LMSYS（RouteLLM）、Comet。
2. 各方案优势：LiteLLM 的生态与 OpenAI 兼容、Portkey/Bifrost 的性能与路由/护栏、Kong/Envoy 的既有网关整合、new-api 的国内模型与分发、OpenRouter 的免运维多模型。
3. 怎么选：自托管与否 → 是否需要 Key/预算/限流 → 是否需要路由/缓存/护栏 → 性能与语言栈 → 许可（AGPL / MIT+EE / 商业）。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 项目状态/许可证截至 2026-12-18

## 关联

- 原理卡：D9 [[02-路由判据-不止置信度]]、[[01-大小模型分工-大模型规划小模型执行]]、[[04-路由错误的代价与兜底]]、[[01-prompt-cache的原理与命中条件]]
