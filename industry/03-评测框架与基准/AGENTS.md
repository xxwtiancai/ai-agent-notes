# 03-评测框架与基准 · 子域 AGENTS

> 遵循 `../AGENTS.md`；下面是本赛道**专有**约束。

## 硬约束

1. **三类东西必须分开写**：评测执行框架（Promptfoo/DeepEval/Inspect）、评测+可观测平台（Opik/Langfuse/Braintrust）、公开基准（SWE-bench/τ-bench/OSWorld）。不要混成「评测工具」一张表。
2. **公开基准 ≠ 产品验收**：每张提到基准的表，必须写它的污染/过拟合风险、评分口径与适用边界，并回链 D3 的陷阱卡；不得把 benchmark 分数写成「可上线」。
3. **不编造分数与排名**：不写「XX 在 SWE-bench 达到 80%」这类无日期、无版本的数字；要写就标「厂商/榜单 2026-xx，待核实」。
4. **LLM-as-judge 必须写前提**：位置偏好、长度偏好、校准与抽检；不得把 LLM judge 当唯一金标。
5. **状态与归属**：Promptfoo 已被 OpenAI 收购（2026-03 宣布，仍 MIT 开源）；TGI 式维护模式要标注；仓库活跃度看 `pushed_at`（如 AgentOps 2026-06）。
6. **许可证**：Ragas 仓库现为 `vibrantlabsai/ragas`（Apache-2.0）；Promptfoo MIT；Inspect MIT；正式引用写清 owner/repo。
7. **代码**：决策函数覆盖「红队 / RAG / Agent CI / 模型榜 / 无合适工具→自建」五种输出。
