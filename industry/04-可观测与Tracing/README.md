# 04-可观测与 Tracing

> **定位**：Agent 的 bug 藏在轨迹里。这一赛道回答：追踪标准是什么（OpenTelemetry GenAI）、埋点库选谁（OpenLLMetry/SDK）、后端用谁（Langfuse/Opik/Phoenix/LangSmith/Weave…）、2025–2026 的并购潮对选型意味着什么。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-可观测生态全景-追踪平台与标准.md` ◆
- [x] `02-可观测选型-OpenTelemetry为轴.md` ★

## 一句话结论

**以 OpenTelemetry GenAI 语义约定为轴埋点（OTLP 导出）**，后端优先能自托管且许可证清晰的开源方案：自建选 **Langfuse**（MIT 核心）或 **Opik**（Apache-2.0），OTel 原生选 **Phoenix**（注意 ELv2 非 OSI）；LangSmith/Weave/Braintrust 适合已在对应生态的团队。2025–2026 并购频繁，**可导出、可替换**比选哪个平台更重要。

## 本赛道要能回答的三问

1. 谁在做：OpenTelemetry（CNCF 标准）、Langfuse（已被 ClickHouse 收购）、Arize（Phoenix）、Comet（Opik）、LangChain（LangSmith）、CoreWeave/W&B（Weave）、Mintlify（Helicone）、ServiceNow（Traceloop/OpenLLMetry）、Datadog/Sentry 等 APM 厂商。
2. 各方案优势：OTel 的厂商中立、Langfuse 的开源完整度、Opik 的 Apache 许可、Phoenix 的 OTel 原生与评估、LangSmith 的 LangChain 集成、Weave 的 W&B 实验生态。
3. 怎么选：部署形态（必须自托管？）→ 是否需要平台内 eval → 是否已有 APM → 许可证（OSI / ELv2 / 商业）→ 退出成本（OTLP 导出 + 数据所有权）。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 项目状态/许可证截至 2026-12-18

## 关联

- 原理卡：D4 [[01-三层模型定义与区别]]、[[03-与OpenTelemetry语义约定的对齐]]、[[02-为什么必须全量留存而不是抽样]]、[[06-告警与SLO]]
- 同层：[[01-评测生态全景-框架与基准]]、[[02-评测选型-自建vs开源vs平台]]
