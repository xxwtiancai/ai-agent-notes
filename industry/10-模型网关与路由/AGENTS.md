# 10-模型网关与路由 · 子域 AGENTS

> 遵循 `../AGENTS.md`；下面是本赛道**专有**约束。

## 硬约束

1. **区分四类**：自托管 API 网关（LiteLLM、Portkey Gateway、Bifrost、Kong、Envoy）、托管网关/SaaS（OpenRouter、Cloudflare AI Gateway）、路由算法/研究（RouteLLM、TensorZero 已归档）、计费/分发平台（one-api/new-api）。
2. **许可证精确**：
   - LiteLLM：MIT 为主 + `litellm/enterprise/` 商业目录（open-core）；
   - Portkey Gateway：MIT；Bifrost：Apache-2.0；Kong：核心 Apache-2.0 + 企业版商业；
   - new-api：**AGPL-3.0**；one-api：MIT（最后推送 2026-01）；
   - RouteLLM：Apache-2.0 但 2024-08 后无推送（研究代码）；TensorZero 已归档（2026-06）。
3. **不写价格与加价比例**：OpenRouter 等计费方式会变，只写形态与需核对的点。
4. **必须写单点风险与隐私**：网关在请求链路上（延迟、可用性、Key 与 prompt 日志）；日志要脱敏；都要有 HA 与 fallback 方案。
5. **路由必须与评测挂钩**：任何「路由省钱」都要写质量损失与兜底（回链 D9 路由评测）；不能只写省了多少钱。
6. **代码**：决策函数覆盖「托管 / 国内生态 / 高性能自建 / 预算限流 / 路由研究」等输出。
