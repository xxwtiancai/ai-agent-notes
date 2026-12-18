# 15-Agent 身份、授权与连接器 · 子域 AGENTS

> 遵循 `../AGENTS.md`；下面是本赛道**专有**约束。

## 硬约束

1. **区分三层**：身份/认证（IdP、OIDC、SPIFFE）、授权策略（OPA/Cedar/OpenFGA/Casbin）、连接器与 OAuth 托管（Composio/Arcade/Nango/商业 IDP）。不要混成「权限工具」一张表。
2. **许可证精确**：Nango 是 **Elastic License 2.0（非 OSI，source-available）**；Composio、Arcade MCP、OPA、Cedar、OpenFGA、Casbin、Keycloak、SPIFFE/SPIRE 为 MIT/Apache-2.0；商业 IDP（Auth0/Okta、WorkOS、Descope、Clerk）为付费 SaaS。
3. **安全红线**：只写机制（OAuth 2.1、PKCE、最小 scope、token 交换 RFC 8693、凭据加密/轮换、审计、撤销、混淆代理），**不写绕过认证/窃取令牌的步骤或 payload**。
4. **必须写「代表用户行事」的边界**：用户 token 不能直接透传给下游工具；区分用户身份与 Agent 服务身份；高风险操作需用户确认/审批。
5. **不写价格**：商业 IDP 的 MAU 定价会变，只写计费形态与需核对点。
6. **代码**：决策函数覆盖「自托管 SSO / 商业 IDP / 关系授权 / 通用策略 / 连接器托管 / 工作负载身份」输出。
