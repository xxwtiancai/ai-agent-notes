# OpenTelemetry_2025_genai-semantic-conventions

> 类型：标准规范（语义约定）
> 一手出处：OpenTelemetry Semantic Conventions for Generative AI（opentelemetry.io/docs/specs/semconv/gen-ai/，2025 版；该规范仍在演进）
> 对应卡片：[[03-与OpenTelemetry语义约定的对齐]]]]、[[02-为什么三层都要有]]]]；分级：P0
> 精读日期：2026-12-19

## 一句话结论
OTel 的 GenAI 语义约定给 Agent 可观测性提供了一套**通用字段名词表**（gen_ai.*），让不同厂商的 tracing 能进同一套后端；但它在快速变动，工程上要"对齐概念、隔离字段"。

## 核心机制（概念层，不逐字段抄录）
- **Span 类型**：模型调用（chat inference）、Agent 调用、工具执行各有约定 span 名与属性；父子关系表达"一次任务里有哪些阶段"。
- **模型属性**：provider/模型名、请求参数（temperature 等）、用量（输入/输出 token）、finish reason；工具属性：工具名、调用参数（需脱敏）。
- **事件**：提示词与补全内容以 event 形式挂在 span 上，并受"内容采集开关"控制（默认应避免记录敏感原文）。
- **指标**：token 用量、操作时长等可映射为 metric。
- 名字与字段在 2025 年内多次调整（如属性前缀/结构变化）——具体字段以你对齐时的规范版本为准（见 opentelemetry.io/docs/specs/semconv/gen-ai/）。

## 数据与实验
- 规范文档不含实验数据；落地兼容性依赖各 SDK 实现（Langfuse/LangSmith 等对 OTel 的支持程度见 industry/04 赛道，按标注日期）。

## 可迁移到工程的结论
- 自己定轨迹 schema 时，**概念对齐 OTel**（trace/span/event + gen_ai 命名），字段可以另外加，别自创一套平行宇宙。
- 内容字段（prompt/completion）与元数据字段分开采集：前者默认关或脱敏，后者全量（D4·02）。
- 把 OTel exporter 当可插拔出口，避免业务代码绑定某一家可观测平台。

## 局限与反驳
- 规范演进快，直接按字段名写死会在升级时集体失配；需要一层适配层。
- OTel 擅长"请求/调用级"追踪，对 Agent 特有的"策略拒绝、审批挂起、记忆写入"等语义覆盖不足，需要自定义 event/attribute 补足（本仓 D6 的审计字段可作参考）。
