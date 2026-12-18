# 14-工作流与 Agent 平台 · 子域 AGENTS

> 遵循 `../AGENTS.md`；下面是本赛道**专有**约束。

## 硬约束

1. **分清「低代码平台」与「持久执行引擎」**：Dify/n8n/Coze/Langflow 是可视化编排；Temporal/Inngest/Trigger.dev/Prefect/Airflow/Kestra 是工作流执行引擎（其中多数不含 LLM 能力，需自己调模型）。不要混成一张表。
2. **许可证逐项准确**：
   - n8n：Sustainable Use License（fair-code，非 OSI）；Inngest：SSPL-1.0（非 OSI）；
   - Dify：modified Apache-2.0（附加限制）；Activepieces/Windmill 为 open-core 或双许可（以 LICENSE 为准）；
   - Temporal、Trigger.dev、Prefect、Kestra、Airflow、Langflow 为 MIT/Apache-2.0；
   - Flowise 已归档（2026-08）；Coze Studio 推送停在 2026-07。
3. **必须写「低代码的代价」**：版本管理/测试/代码审查/调试困难、锁定、复杂分支表达能力；不要在卡片里把低代码写成生产默认。
4. **长任务必须有持久执行**：写清检查点、幂等、补偿/回滚、超时与人工审批；不要用定时脚本硬撑。
5. **安全**：工作流里的工具凭据、Webhook 鉴权、多租户隔离、导入第三方模板的供应链风险。
6. **代码**：决策函数覆盖「低代码/业务用户 / 开发者 / 长任务 / 严格 OSI 许可 / 事件驱动」等输出。
