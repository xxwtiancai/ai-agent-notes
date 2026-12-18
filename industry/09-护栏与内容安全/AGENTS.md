# 09-护栏与内容安全 · 子域 AGENTS

> 遵循 `../AGENTS.md`；下面是本赛道**专有**约束。

## 硬约束

1. **分层写清**：模型护栏（分类器）、规则/流程护栏（Colang/校验器）、PII 脱敏、红队扫描、云内容安全 API。不要把「护栏」写成一个开关。
2. **不承诺「防住注入」**：模型护栏可被绕过/自身可被注入；必须写「护栏是纵深之一，防线靠权限 + 隔离 + 审批 + 输出校验」（回链 D6）。**禁止写可用攻击 payload**，用 `[PAYLOAD_PLACEHOLDER]`。
3. **许可证精确**：
   - PurpleLlama（Llama Guard、Prompt Guard）是 **Llama 3.x Community License（自定义，非 OSI）**，商用需读条款；
   - Granite Guardian、WildGuard（仓库 Apache-2.0）、NeMo Guardrails、Guardrails AI、Garak 为 Apache-2.0；
   - PyRIT、Presidio 为 MIT；ShieldGemma 为 Gemma 许可（模型卡）。
4. **必须写误杀/漏放**：给业务评测集上的 FPR/FNR（或 precision/recall）验收方法与延迟/成本增量；不能只写「更安全」。
5. **写状态**：Rebuff 已归档（2024-08）；PyRIT 已迁到 `microsoft/PyRIT`。
6. **代码**：决策函数覆盖「自托管 vs 云、PII、注入、输出审核、红队」等组合。
