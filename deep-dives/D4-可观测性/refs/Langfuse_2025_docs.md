# Langfuse_2025_docs

> 类型：开源项目官方文档
> 一手出处：Langfuse 文档（langfuse.com/docs，2025 版；开源仓库 langfuse/langfuse）
> 对应卡片：[[01-三层模型定义与区别]]]]、[[01-最小必要字段清单]]]]、[[01-bad-case回流闭环]]]]、[[01-Langfuse-LangSmith-Braintrust对比]]]]；分级：P0
> 精读日期：2026-12-19

## 一句话结论
Langfuse 把可观测性做成 Agent 团队能直接用的四件套：**trace 树 + 会话视图 + 评分（scores）+ 数据集与评测**——适合自建、用来学原理。

## 核心机制
- **数据模型**：trace（一次请求/任务）→ observation（span / generation / event），generation 记录模型输入输出、token、成本；session 把多轮 trace 串成会话（多轮 Agent 必需）。
- **OTEL 接入**：原生 SDK 之外支持 OpenTelemetry  exporters，trace 字段与 OTel GenAI 语义对齐（具体映射字段以 Langfuse 文档当前版本为准）。
- **评分与标注**：score 可来自代码（断言）、LLM judge、人工标注；标注结果回流到 dataset 做回归评测。
- **Prompt 管理**：prompt 版本化，trace 里记录所用版本，支持 A/B 对比。
- **自建**：Docker Compose 部署，Postgres + ClickHouse 作存储（自建成本与运维复杂度随数据量与部署规模而定，见官方 self-hosting 文档）。

## 数据与实验
- 文档未提供独立第三方性能对比；与 LangSmith / Braintrust 的选型对比见本仓 `deep-dives/D4-可观测性` 卡片与 industry 第 04 赛道（按 2026-12 口径）。

## 可迁移到工程的结论
- 做最小自建方案时先抄它的数据模型：trace/span/generation 三层 + session 聚合（`code/01_tracing.py` 就是同一形状）。
- 把"轨迹 → 人工标注 → 数据集 → 回归"打通，观测平台才不只是"看日志"（`code/07_badcase_to_dataset.py`）。
- generation 级必须记录 token/成本/版本，才能做成本归因与版本回退（D4·03）。

## 局限与反驳
- 自建需要维护多组件存储，数据量大时成本与查询性能都要单独设计（冷热分层）。
- 开源版与云版能力有差异（评测、权限等），选型时须核对版本与许可证（见 industry/04）。
