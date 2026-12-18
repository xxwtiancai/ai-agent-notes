# 15-Agent 身份、授权与连接器

> **定位**：Agent 代表用户/组织访问外部系统时的三件事：**身份**（谁在调：用户、服务、工作负载）、**授权**（能做什么：RBAC/ABAC/ReBAC/策略）、**连接器与 OAuth**（怎么安全拿到并托管第三方凭据）。涉及 Composio、Arcade、Nango、Auth0/Okta/WorkOS、OPA、Cedar、OpenFGA、Casbin、Keycloak、SPIFFE/SPIRE。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-Agent身份与连接器全景.md` ◆
- [x] `02-授权选型-OAuth连接器与策略引擎.md` ★

## 一句话结论

身份与授权是三个正交层：**认证/令牌**（企业 SSO 用 Keycloak 或商业 IDP；服务间用 SPIFFE/SPIRE）、**授权策略**（OPA 通用策略 / Cedar 可分析策略 / OpenFGA 关系授权 / Casbin 库）、**连接器与 OAuth 托管**（**Composio** 生态最大、MIT；**Arcade** MCP 原生；**Nango** 连接器多但 **Elastic License 2.0 非 OSI**）。**最小权限 + 凭据托管 + 用户可撤销**是底线，不要把用户 token 透传给工具（混淆代理）。

## 本赛道要能回答的三问

1. 谁在做：Composio、Arcade、Nango；身份厂商 Auth0/Okta、WorkOS、Descope、Clerk；开源身份 Keycloak（Red Hat）、SPIFFE/SPIRE（CNCF）；策略引擎 OPA（CNCF）、Cedar（AWS）、OpenFGA、Casbin。
2. 各方案优势：Composio 的连接器数量与 agent 生态、Arcade 的 MCP 原生与工具级授权、Nango 的连接器覆盖与自托管、OPA 的通用性与生态、Cedar 的可分析语义、OpenFGA 的关系授权、Keycloak 的自托管 SSO。
3. 怎么选：用户身份 or 服务身份 → 授权模型（角色/属性/关系）→ 是否必须自托管/OSI 许可 → 外部连接器数量（自建 vs 平台）→ 审计与撤销要求。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 状态/许可证截至 2026-12-18

## 关联

- 原理卡：D6 [[01-Agent的身份模型]]、[[02-初始认证与授权]]、[[03-为什么需要连续认证]]、[[07-代表用户行事的权限边界]]、[[05-凭据托管与密钥轮换]]
