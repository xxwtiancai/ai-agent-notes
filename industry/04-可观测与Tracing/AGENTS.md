# 04-可观测与 Tracing · 子域 AGENTS

> 遵循 `../AGENTS.md`；下面是本赛道**专有**约束。

## 硬约束

1. **区分三层，不许混写**：标准（OpenTelemetry GenAI 语义约定）、埋点/Instrumentation（OTel SDK、OpenLLMetry、厂商 SDK）、后端/平台（Langfuse、Opik、Phoenix、LangSmith、Weave、Datadog…）。
2. **许可证必须精确**：Phoenix 是 **Elastic License 2.0（source-available，非 OSI）**；Langfuse 是 **MIT 核心 + `ee/` 企业目录**；LangSmith/Weave 平台商业、Braintrust 平台商业（SDK 开源）；不要把「SDK 开源」写成「平台开源」。
3. **必须写 2025–2026 并购/归属变化**（至少：Langfuse→ClickHouse 2026-01；Helicone→Mintlify 2026-03；Traceloop/OpenLLMetry→ServiceNow 2026-03；W&B/Weave→CoreWeave 2025）。标注「据公开报道/官方公告，以最新为准」。
4. **OTel GenAI 语义约定是演进中的**：属性名、事件与指标仍可能变；写清「以官方文档版本为准」，不要编造已稳定的属性列表。
5. **隐私**：trace 里常有完整 prompt/工具输出/用户数据；必须写脱敏、采样、留存期限与访问控制（回链 D6 数据安全）。
6. **决策函数**：覆盖「已有 APM」「必须自托管」「仅在 LangChain 生态」「仅需 OTel 事件」等输入。
7. 代码只用标准库，可运行带 assert。
