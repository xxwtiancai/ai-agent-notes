# Agent 身份与连接器全景

> **一句话结论**：Agent 身份授权分三层 —— **身份/认证**（Keycloak、SPIFFE/SPIRE、商业 IdP）、**授权策略**（OPA、Cedar、OpenFGA、Casbin）、**连接器与 OAuth 托管**（Composio、Arcade、Nango）；**Composio 生态最大（MIT 核心）、Arcade 偏 MCP 原生、Nango 连接器多但 ELv2 非 OSI**；不要把「连接器平台」当成「授权引擎」，也不要让用户 token 裸奔到工具。

- **深度**：◆
- **所属**：industry / 15-Agent 身份、授权与连接器
- **依赖**：[[01-Agent的身份模型]]、[[02-初始认证与授权]]
- **后续**：[[02-授权选型-OAuth连接器与策略引擎]]

---

## 0. 这个问题在问什么

「Agent 怎么安全地代表用户调外部系统？权限用什么做？OAuth 自己接还是用平台？」—— 面试官要听：你区分用户身份/服务身份/工作负载身份、授权模型（RBAC/ABAC/ReBAC/策略）、以及连接器平台的取舍与合规风险。

## 1. 核心框架

```
Agent 访问外部系统的三层

  身份/认证                授权策略                    连接器 / OAuth 托管
  ├ Keycloak（自托管 IdP） ├ OPA（通用策略 Rego）      ├ Composio（MIT 核心，多连接器）
  ├ 商业 IdP（Auth0/       ├ Cedar（可分析策略）        ├ Arcade（MCP 原生 + 工具授权）
  │ Okta/WorkOS/Descope）  ├ OpenFGA（关系授权 ReBAC）  ├ Nango（ELv2，连接器多）
  ├ SPIFFE/SPIRE（工作负载） ├ Casbin（策略库）           └ 自建（OAuth 2.1 + vault + oauth4webapi）
  └ 用户 OAuth/OIDC 登录
        │                        │                              │
        └───────────── Agent 运行时（最小权限 + 审批 + 审计）───┘
                          用户 token 不透传给下游（混淆代理）
```

**A. 连接器与 OAuth 托管**（★ 与状态：GitHub API 2026-12-18）

| 项目 | 维护方 | 许可证 | 定位 | 核心优势 | 软肋 / 状态 |
|---|---|---|---|---|---|
| Composio ★31.6k | Composio | MIT 核心（托管平台商业） | 工具/连接器平台（1000+ 集成，OAuth 托管，MCP 支持） | 连接器最多、省去逐家 OAuth 对接、Agent 生态成熟 | 托管凭据/数据流需评估合规；OSS 与平台功能有差异；工具质量参差 | 活跃 |
| Arcade ★1.1k（arcade-mcp） | Arcade AI | MIT（平台商业） | MCP Server 框架 + 工具授权/托管 | MCP 原生、工具级授权、企业 auth 支持 | 生态与社区小；托管能力商业 | 活跃 |
| Nango ★13.5k | Nango | **Elastic License 2.0（非 OSI）** | 1800+ API 的 OAuth 连接器与数据同步 | 连接器覆盖广、可自托管、同步能力 | ELv2 限制托管转售；非 OSI 开源 | 活跃 |
| 商业身份厂商（Auth0/Okta、WorkOS、Descope、Clerk 等） | 各公司 | 商业 SaaS | 面向应用的认证/授权（OIDC/SAML/SCIM、Token Vault 等） | 企业 SSO、合规成熟、减少自建身份运维 | 按量计费（MAU）、绑定、数据出域；Agent 特有能力仍在演进（以厂商文档为准） | 活跃 |

**B. 授权策略与身份基础设施**

| 项目 | 维护方 | 许可证 | 定位 | 核心优势 | 软肋 / 状态 |
|---|---|---|---|---|---|
| Open Policy Agent（OPA）★12.6k | CNCF（毕业） | Apache-2.0 | 通用策略引擎（Rego） | 生态标准、K8s/网关/服务广泛集成、策略即代码、可审计 | Rego 学习曲线；无状态决策要配数据源；性能要设计 |
| Cedar ★2.0k | AWS | Apache-2.0 | 授权策略语言 + 引擎 | 默认拒绝、语义清晰、可形式化分析；商业版 Amazon Verified Permissions | 生态与工具链小于 OPA | 活跃 |
| OpenFGA ★6.3k | OpenFGA 社区（CNCF 生态） | Apache-2.0 | 关系型授权（ReBAC，Zanzibar 风格） | 细粒度关系授权（文档/项目/租户）、可扩展 | 关系建模与一致性权衡；引入新服务 | 活跃 |
| Casbin ★20.6k | Casbin 社区 | Apache-2.0 | 多语言访问控制库（ACL/RBAC/ABAC） | 库形态、集成简单、多语言支持广 | 只是库：无审计/管理面/分布式存储 | 活跃 |
| Keycloak ★38.4k | Red Hat / CNCF | Apache-2.0 | 自托管 IAM（OIDC/SAML、用户联邦） | 自托管 SSO 事实标准、OAuth2/OIDC 全、权限管理 | 运维与主题定制成本高 | 活跃 |
| SPIFFE / SPIRE ★2.7k | CNCF（毕业） | Apache-2.0 | 工作负载身份（SVID/mTLS） | 服务间零信任身份、跨集群、免静态密钥 | 运维/学习门槛；不解决用户身份 | 活跃 |
| oauth4webapi ★813 | panva（社区） | MIT | 低层 OAuth2/OIDC 客户端库（JS） | 规范严谨、轻量、易审计 | 只是客户端库，vault/授权流程要自己搭 | 活跃 |

## 2. 最小模板

```python
# 身份/授权工具目录（2026-12-18 快照）
AUTH = {
    "composio": {"layer": "connector",  "license": "MIT-core",    "self_host": True, "osi": True,  "state": "active"},
    "arcade":   {"layer": "connector",  "license": "MIT",         "self_host": True, "osi": True,  "state": "active"},
    "nango":    {"layer": "connector",  "license": "Elastic-2.0", "self_host": True, "osi": False, "state": "active"},
    "opa":      {"layer": "policy",     "license": "Apache-2.0",  "self_host": True, "osi": True,  "state": "active"},
    "cedar":    {"layer": "policy",     "license": "Apache-2.0",  "self_host": True, "osi": True,  "state": "active"},
    "openfga":  {"layer": "policy",     "license": "Apache-2.0",  "self_host": True, "osi": True,  "state": "active"},
    "casbin":   {"layer": "policy-lib", "license": "Apache-2.0",  "self_host": True, "osi": True,  "state": "active"},
    "keycloak": {"layer": "idp",        "license": "Apache-2.0",  "self_host": True, "osi": True,  "state": "active"},
    "spire":    {"layer": "workload-id","license": "Apache-2.0",  "self_host": True, "osi": True,  "state": "active"},
}


def auth_tools(*, layer=None, self_host=None, osi_only=True):
    return sorted(
        k for k, v in AUTH.items()
        if (layer is None or v["layer"] == layer)
        and (self_host is None or v["self_host"] == self_host)
        and (not osi_only or v["osi"])
    )


assert auth_tools(layer="connector", osi_only=True) == ["arcade", "composio"]
assert "nango" not in auth_tools(osi_only=True) and "nango" in auth_tools(osi_only=False)
assert auth_tools(layer="policy") == ["cedar", "opa", "openfga"]
assert auth_tools(layer="workload-id") == ["spire"]
print("连接器（含非 OSI）:", auth_tools(layer="connector", osi_only=False))
```

## 3. 变体与权衡

| 路线 | 代表 | 优势 | 代价 | 何时不用 |
|---|---|---|---|---|
| 连接器平台（托管 OAuth） | Composio、Arcade、Nango | 省去逐家 OAuth 对接与令牌刷新，支持多 Agent | 凭据经第三方/平台、合规评估、工具质量、锁定（Nango ELv2） | 只接 1–2 个自家系统，自建更简单 |
| 自建 OAuth + vault | oauth4webapi + KMS/Vault + 自研连接器 | 完全可控、数据不出域、可审计 | 每个 provider 的 OAuth 差异与维护成本高 | 需要接几十家 SaaS 且无团队 |
| 通用策略引擎 | OPA | 生态广、可集中策略、适配 K8s/网关 | Rego 学习成本、无状态需配数据 | 仅需库内简单 RBAC |
| 可分析策略 | Cedar | 默认拒绝、易验证、清晰 | 生态较小 | 需要复杂动态数据/生态集成 |
| 关系授权 | OpenFGA | 细粒度共享（文档/项目/组织）建模自然 | 需维护关系元组与一致性 | 权限仅按角色/租户 |
| 自托管 IdP | Keycloak | 免费可控、SSO 全 | 运维重、升级需谨慎 | 无身份运维团队 → 商业 IdP |
| 工作负载身份 | SPIFFE/SPIRE | 服务间免静态密钥、零信任 | 运维复杂、不覆盖用户身份 | 单机/无 mTLS 需求 |

## 4. 坑与边界

- **混淆代理（confused deputy）**：Agent 拿了高权限 token 替用户做不该做的事；必须把「用户身份 + Agent 身份 + 工具 scope」分开，按用户授权做 token 交换（RFC 8693）而非透传。
- **凭据管理**：加密存储（KMS/Vault）、轮换、最小 scope、每租户隔离、撤销与审计；绝不能进 prompt/日志/仓库。
- **许可**：Nango ELv2 非 OSI；Composio/Arcade 开源核心 vs 托管平台边界；商业 IdP 计费按 MAU。
- **连续认证**：长会话/高风险操作需要重新认证或升级认证（D6 连续认证卡），不能一次登录永久授权。
- **审计与可撤销**：谁在何时以谁身份调了什么；用户撤权要立即生效（token 撤销/短时令牌）。
- **数据合规**：连接器平台会接触业务数据与 token，跨境/出域/DPA 要评估；敏感场景自建或私有化。

## 5. 面试问答

**Q1：Agent 代表用户调 OpenAI/Google/GitHub，权限怎么设计？**
A：用户 OAuth 登录（OIDC）→ 按最小 scope 授权 → 服务端保存加密 refresh token（按租户隔离）→ Agent 执行时用短期 access token，并把「用户身份」与「Agent 服务身份」都写入审计；高风险写操作要求二次确认或审批。绝不把 refresh token 放进 prompt/工具参数。
- 追问：为什么不能让 Agent 直接用管理员 token？→ 最小权限与归因都失效；一旦被注入或误操作影响面巨大；也违反用户授权边界。

**Q2：连接器用 Composio/Nango 还是自己写？**
A：接 1–3 个系统自建（oauth4webapi + vault）；接几十个 SaaS 才考虑平台（Composio 生态大/MIT 核心；Nango 连接器多但 ELv2）。选平台前评估数据出域、凭据归属、能否导出/撤销与价格；核心敏感系统永远自建或私有化。
- 追问：Nango 的 ELv2 有什么限制？→ 不能把其软件作为托管服务转售/提供；自用可但需法务核对条款版本。

**Q3：OPA、Cedar、OpenFGA 怎么选？**
A：规则集中、要跨 K8s/API 网关统一策略 → OPA；要可形式化验证的授权语言、AWS 生态 → Cedar；细粒度「谁能访问哪个文档/项目」 → OpenFGA（ReBAC）；只是应用内简单角色控制 → Casbin 或自己写。可组合：身份（Keycloak）+ 关系授权（OpenFGA）。

## 6. 关联卡片

- 原理：[[01-Agent的身份模型]]、[[02-初始认证与授权]]、[[03-为什么需要连续认证]]、[[04-跨Agent的身份传递]]、[[05-凭据托管与密钥轮换]]、[[07-代表用户行事的权限边界]]
- 同层：[[02-授权选型-OAuth连接器与策略引擎]]、[[02-MCP与A2A选型-自建与托管]]
- 落地：[[04-审批流与HITL的设计]]（D6）

## 待补 TODO

- [ ] 补 OAuth 2.1 + PKCE + token exchange 的最小流程与审计字段
- [x] 口径：Composio / Nango / Arcade 的凭据存储与导出自托管能力以各家官方文档（访问日期）为准
- [ ] 补 OpenFGA 与 OPA 在 Agent 工具授权上的组合示例
