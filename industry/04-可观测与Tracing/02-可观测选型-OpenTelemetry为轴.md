# 可观测选型-OpenTelemetry为轴

> **一句话结论**：**埋点与后端解耦**：应用侧统一用 OTel SDK / OpenLLMetry 产出 OTLP（GenAI 语义约定），经 Collector 分流到「后端平台 + 自有对象存储」；后端按三道闸选 —— 必须自托管且 OSI → **Langfuse/Opik**；要 OTel 原生 + 强评估 → **Phoenix**（接受 ELv2）；已深绑 LangChain → **LangSmith**；已有 APM → 先用其 LLM 模块 + 独立 trace 库兜底。

- **深度**：★
- **所属**：industry / 04-可观测与 Tracing
- **依赖**：[[01-可观测生态全景-追踪平台与标准]]、[[03-与OpenTelemetry语义约定的对齐]]
- **后续**：[[01-最小必要字段清单]]

---

## 0. 这个问题在问什么

「你们的 Agent 可观测方案怎么定？自建还是 SaaS？数据放哪？换工具要重来吗？」—— 面试官要听的是**架构与退出成本**，不是报一个平台名。核心答案应包含：OTLP 出口、Collector、脱敏/采样、评估回流、许可证判断。

## 1. 核心框架

```
推荐参考架构（埋点一次，后端可换）

 Agent 应用 / 工具 / 检索
      │  OTel SDK + OpenLLMetry（自动埋点 gen_ai.*）
      ▼
 OTLP ──► OpenTelemetry Collector ──┬─► 后端 A：Langfuse / Opik / Phoenix（看板、评估、回放）
                                    ├─► 后端 B：已有 APM（Datadog/Sentry/PostHog）
                                    └─► 自有存储：S3/ClickHouse（原始 trace，防厂商关停）
      ▲
      └── 评估 & bad case 回流（Promptfoo/DeepEval/Inspect，见 03 赛道）
```

**后端选型五问（按顺序淘汰）**

1. 数据能不能出域？不能 → 只能自托管（Langfuse / Opik / Phoenix / MLflow）。
2. 许可证要求 OSI？要 → 排除 Phoenix（ELv2）、LangSmith、Weave、Braintrust 平台。
3. 是否重度使用 LangChain/LangGraph？是 → 评估 LangSmith 的省事收益 vs 锁定。
4. 是否已有 APM（Datadog/Sentry/PostHog）？有 → 先评估其 LLM 模块是否够用，同时保留 OTLP 独立存储。
5. 是否需要平台内评估/标注/报表？要 → Langfuse（开源）/ LangSmith（商业）/ Braintrust（商业）。

**成本与风险对比**

| 方案 | 首次接入 | 持续成本 | 锁定风险 | 适合团队 |
|---|---|---|---|---|
| OTel + Langfuse 自托管 | 1–2 天（含部署） | 存储 + 运维（ClickHouse/Postgres） | 低（MIT 核心、OTLP 可导） | 有基础设施、合规敏感 |
| OTel + Opik 自托管 | 1–2 天 | 同上 | 低（Apache-2.0） | 要宽松许可、可私有化 |
| OTel + Phoenix | 半天 | 低（单机可跑） | 中（ELv2 条款） | 评测驱动、已有 OTel |
| LangSmith | 小时级 | 按量计费 | 高（闭源数据格式） | LangChain/LangGraph 团队 |
| 已有 APM 的 LLM 模块 | 小时级 | 现有合同内 | 中（按量包） | 企业已有统一监控 |

## 2. 最小模板

```python
def choose_observability(*, self_host: bool, osi_only: bool = False,
                         eval_needed: bool = True, langchain_heavy: bool = False,
                         existing_apm: str = "none") -> dict:
    """
    existing_apm: none | datadog | sentry | posthog
    返回 {"instrumentation", "backend", "raw_store", "note"}
    """
    instr = "OTel SDK + OpenLLMetry（OTLP 导出）"
    if existing_apm != "none":
        return {"instrumentation": instr,
                "backend": f"{existing_apm} 的 LLM 模块（先用现有合同）",
                "raw_store": "自有 S3/ClickHouse 留存原始 trace",
                "note": "APM 覆盖告警与成本告警；深度轨迹分析仍建议接一个专工具"}
    if self_host:
        if osi_only:
            backend = "langfuse（MIT 核心 + ee/）" if eval_needed else "opik（Apache-2.0）"
        else:
            backend = "phoenix（ELv2，OTel 原生）" if eval_needed else "langfuse 或 opik"
        return {"instrumentation": instr, "backend": backend,
                "raw_store": "自有对象存储（OTLP 归档）", "note": "自托管需看护存储与升级"}
    if langchain_heavy:
        return {"instrumentation": instr, "backend": "langsmith（LangChain 生态，商业）",
                "raw_store": "自有对象存储（OTLP 归档）", "note": "控制出海数据量，保留 OTLP 出口"}
    return {"instrumentation": instr,
            "backend": "langfuse cloud / braintrust（两周 POC 比价与体验）",
            "raw_store": "自有对象存储（OTLP 归档）", "note": "避免只依赖单一 SaaS"}


a = choose_observability(self_host=True, osi_only=True)
assert a["backend"].startswith("langfuse") and "OTel" in a["instrumentation"]
assert choose_observability(self_host=True, osi_only=False)["backend"].startswith("phoenix")
assert "datadog" in choose_observability(self_host=False, existing_apm="datadog")["backend"]
assert choose_observability(self_host=False, langchain_heavy=True)["backend"].startswith("langsmith")
assert "raw_store" in choose_observability(self_host=False)
print(a["backend"], "|", a["raw_store"])
```

## 3. 变体与权衡

| 组合 | 适用场景 | 优点 | 代价 | 何时不用 |
|---|---|---|---|---|
| OTel + 自托管 Langfuse | 合规敏感、要 eval + prompt 管理 | 数据不出域、开源完整、可回放 | 运维成本、ClickHouse 资源 | 无基础设施的小团队 |
| OTel + 自托管 Opik | 要 Apache 许可、评测一体 | 许可最宽松、上手快 | 生态与集成较少 | 需要复杂 prompt 管理 |
| OTel + Phoenix | 评测/实验驱动、已有 OTel | OTel 原生、轻量、eval 强 | ELv2 非 OSI；企业规模看商业版 | 禁止 source-available 许可的公司 |
| LangSmith | 全栈 LangChain/LangGraph | 零集成成本、功能齐 | 闭源、数据出域、迁移难 | 多云/私有化、成本敏感 |
| APM 模块 + 独立 trace 存档 | 企业已有统一监控 | 采购简单、告警统一 | Agent 语义浅 | 需要深度轨迹回放与评测联动 |
| 代理式（Helicone） | 快速看成本/缓存/错误 | 改 URL 即用 | 代理链路风险、功能偏观测 | 高 QPS SLO、强合规 |

## 4. 坑与边界

- **先埋点后选后端**：不要先在业务代码里 import 某平台 SDK；统一走 OTel/OpenLLMetry，切换后端只换 Collector exporter。
- **数据主权**：trace 含完整 prompt 和用户输入。采集侧先脱敏（保留结构、掩码值），并设留存期限（见 D4 [[05-脱敏在采集侧还是存储侧]]、D6 数据安全）。
- **采样与成本**：错误与慢请求全留、成功请求抽样；trace 表按天分区、冷存归档。全量存大 prompt 可能比 LLM 账单更贵。
- **异步上下文**：队列/子 Agent/工具有时丢 `traceparent`，需要显式透传与中间件注入，否则轨迹断成孤岛。
- **ELv2 与 open-core**：Phoenix 不是 OSI；Langfuse 企业功能在 `ee/`；购买前让法务看 LICENSE。
- **厂商变化**：2025–2026 多起并购/关停（Humanloop 关停、Langfuse→ClickHouse、Traceloop→ServiceNow、Helicone→Mintlify）。**架构上接受「后端会换」这个事实**。
- **追踪不是目的**：没有错误分类与告警规则的 trace 没人看；至少定义 3 个告警：错误率、p95、单任务 token 突增。

## 5. 面试问答

**Q1：你会怎么从零搭一套 Agent 可观测？**
A：第一步统一 OTel 埋点与 trace 结构（会话/任务/step/LLM 调用/工具调用/检索）；第二步上 Collector，同时写后端（首期 Langfuse 自托管或 Cloud）与对象存储归档；第三步接告警（错误率、p95、token 突增）与错误分析流程；第四步把 bad case 回流成评测集。技术核心是「一次埋点、多处消费、随时可换」。
- 追问：存储太贵怎么办？→ 分层留存：错误全量久存、成功采样短期；冷数据归档到对象存储，只索引元数据；对 prompt 做压缩/脱敏。

**Q2：Langfuse 自托管和 LangSmith SaaS 怎么取舍？**
A：合规与数据主权优先选 Langfuse 自托管（MIT 核心可审计），代价是运维；团队全在 LangChain/LangGraph 且能接受云上数据，LangSmith 集成最省事。不管选哪个，都走 OTel 出口保留可迁移性。
- 追问：怎么算自托管的 TCO？→ 机器/存储（ClickHouse 磁盘）+ 备份 + 升级人力（约 0.2–0.5 人）+ 安全审计；和 SaaS 按量费对比，通常量大才划算。

**Q3：如何保证追踪数据不泄露敏感信息？**
A：在采集侧脱敏（PII/密钥正则或 Presidio），默认不记录完整系统提示中的密钥；工具参数按字段白名单记录；按租户分库/行级权限；设置留存期限与删除接口；访问走审计日志。
- 追问：脱敏会不会影响排查？→ 保留结构与哈希（如 `user_id_hash`），必要时在受控环境用原始数据复现；权衡可查性与合规。

## 6. 关联卡片

- 原理：[[03-与OpenTelemetry语义约定的对齐]]、[[01-最小必要字段清单]]、[[05-脱敏在采集侧还是存储侧]]、[[01-该设哪些告警指标]]、[[01-成本归因模型-任务用户版本模块]]
- 同层：[[01-可观测生态全景-追踪平台与标准]]、[[02-评测选型-自建vs开源vs平台]]、[[02-轨迹脱敏的合规要求]]
- 落地：[[01-成本归因的口径定义]]（D9）

## 待补 TODO

- [ ] 补 OpenTelemetry Collector 配置样例（脱敏 processor + 双 exporter）
- [ ] 补 Langfuse 自托管资源估算与备份方案
- [ ] 补 2026 年 OTel GenAI 语义约定正式度（experimental/stable）核对
