# 授权选型-OAuth连接器与策略引擎

> **一句话结论**：按三个正交问题选 —— **用户怎么登录**（自托管 SSO → Keycloak；无运维 → 商业 IdP）、**能做什么**（角色 → Casbin/应用表；属性 → Cedar/OPA；关系 → OpenFGA；统一策略 → OPA）、**怎么安全连外部**（≤3 家自建 OAuth 2.1 + vault；大量 SaaS 才评估 Composio/Nango，注意 Nango 是 ELv2）。**服务间身份**再用 SPIFFE/SPIRE。核心底线：**用户 token 不透传、最小 scope、可撤销、全审计**。

- **深度**：★
- **所属**：industry / 15-Agent 身份、授权与连接器
- **依赖**：[[01-Agent身份与连接器全景]]、[[07-代表用户行事的权限边界]]
- **后续**：[[04-跨Agent的身份传递]]

---

## 0. 这个问题在问什么

「Agent 的用户登录、工具权限、OAuth 连接器怎么落地？用 OPA 还是 OpenFGA？Composio 能不能直接用？」—— 面试官要一份能落地的架构：身份认证、授权模型、凭据托管、撤销与审计，并知道每个选择的代价与许可风险。

## 1. 核心框架

```
Agent 身份授权架构（参考）

  用户 ──OIDC 登录──► IdP（Keycloak / 商业 IdP）
                        │ 发用户令牌（短时）
                        ▼
  用户请求 ──► Agent 服务（服务身份 / SPIFFE SVID）
                 │  ① 鉴权：谁能用这个 Agent、哪个租户
                 │  ② 授权：OPA/Cedar/OpenFGA 判定「这个用户通过这个 Agent 能否调这个工具」
                 │  ③ 凭据：从 vault 取该用户的第三方 OAuth token（加密、按租户隔离）
                 │  ④ 执行：工具调用带最小 scope；写操作审批/二次确认
                 │  ⑤ 审计：who(用户+Agent) · what(工具+参数摘要) · when · result
                 ▼
  外部 SaaS（OAuth 2.1 / REST / MCP）
```

**决策表**

| 需求 | 首选 | 备选 | 何时不用 |
|---|---|---|---|
| 自托管企业 SSO | Keycloak | 商业 IdP | 没身份运维 → 商业 IdP |
| 无运维、快速接企业 SSO/SCIM | Auth0/Okta、WorkOS、Descope、Clerk | Keycloak | 数据不能出域 |
| 简单角色权限 | Casbin 或应用内 RBAC 表 | OPA | 需要跨服务统一策略 |
| 属性/上下文相关授权 | Cedar、OPA | — | 仅角色即可 |
| 文档/项目/组织级共享 | OpenFGA（ReBAC） | Cedar + 关系表 | 无关系型共享需求 |
| 统一策略即代码（K8s/网关/服务） | OPA | Cedar | 只在一个服务内用 |
| 服务间零信任身份 | SPIFFE/SPIRE | mTLS + 证书管理 | 单机/内网简单部署 |
| ≤3 个外部系统 OAuth | 自建（oauth4webapi + KMS/Vault） | Arcade（MCP 原生） | — |
| 大量 SaaS 连接器 | Composio（MIT 核心）/ Nango（ELv2 自托管） | Arcade | 数据不能经第三方或敏感系统自建 |

## 2. 最小模板

```python
def choose_auth_stack(*, need_sso: bool = False, self_host: bool = True,
                      connectors: int = 0, authz: str = "rbac",
                      service_to_service: bool = False) -> dict:
    """
    authz: rbac | abac | rebac | policy
    """
    if self_host:
        idp = "keycloak（Apache-2.0，自托管 OIDC/SAML" + ("，含 SSO）" if need_sso else "）")
    else:
        idp = "商业 IdP（Auth0/Okta、WorkOS、Descope；按 MAU 计费，SSO/SCIM 开箱）"
    authz_engine = {
        "rbac":   "casbin（库）或应用内角色表；跨服务统一再上 OPA",
        "abac":   "cedar（可分析策略）或 opa（Rego）",
        "rebac":  "openfga（关系授权/共享）",
        "policy": "opa（CNCF，策略集中管理）",
    }[authz]
    if connectors <= 3:
        connector = "自建 OAuth 2.1（PKCE）+ KMS/Vault 托管凭据"
    elif self_host:
        connector = "自建为主；Nango（ELv2，非 OSI）或 Composio 自托管前先核对许可"
    else:
        connector = "Composio（MIT 核心，连接器多）或 Nango；评估数据出域与凭据归属"
    workload = "SPIFFE/SPIRE（SVID/mTLS 服务身份）" if service_to_service else "none"
    return {"idp": idp, "authz": authz_engine, "connector": connector,
            "workload": workload,
            "note": "用户 token 不透传给下游；短期令牌 + 最小 scope + 可撤销 + 全审计"}


a = choose_auth_stack(need_sso=True, self_host=True)
assert a["idp"].startswith("keycloak") and a["connector"].startswith("自建 OAuth")
b = choose_auth_stack(self_host=False, authz="rebac", connectors=20)
assert b["idp"].startswith("商业 IdP") and b["authz"].startswith("openfga")
assert b["connector"].startswith("Composio")
assert choose_auth_stack(authz="policy")["authz"].startswith("opa")
assert choose_auth_stack(authz="abac")["authz"].startswith("cedar")
assert choose_auth_stack(service_to_service=True)["workload"].startswith("SPIFFE")
print("自托管 + 关系授权 + 20 连接器 →", choose_auth_stack(authz="rebac", connectors=20))
```

## 3. 变体与权衡

| 组合方案 | 组成 | 优点 | 代价 | 何时不用 |
|---|---|---|---|---|
| 自托管全家桶 | Keycloak + OPA/OpenFGA + 自建 OAuth + Vault | 数据不出域、可控、可审计 | 运维与开发成本高、要安全团队 | 小团队/快速上线 |
| 商业 IdP + 开源策略 | Auth0/WorkOS + OPA/OpenFGA | SSO 省事、策略可控 | MAU 计费、身份数据在第三方 | 完全私有化要求 |
| 连接器平台 | Composio/Nango + 商业 IdP | 最快接几十家 SaaS | 凭据经平台、合规评估、锁定/许可 | 核心系统/敏感数据 |
| 轻量自建 | Keycloak/Casbin + 少量自建 OAuth | 简单、够用、透明 | 每加一个 provider 要写适配 | 要接大量 SaaS |
| 零信任服务身份 | SPIFFE/SPIRE + mTLS | 服务间免静态密钥、跨集群 | 运维复杂、不解决用户授权 | 单机/简单内网 |

**POC / 上线验收清单**

1. 只读工具与写工具的 scope 分离；写操作是否需审批/二次确认。
2. 撤销测试：用户撤权/断开连接后，Agent 是否立即不能调用（短时令牌 + 撤销检查）。
3. 租户隔离：A 租户的 token/记忆/日志 B 租户不可见。
4. 审计：每次工具调用能追到 用户 + Agent 实例 + 工具 + 参数摘要 + 结果。
5. 许可与出域：连接器/IdP 的 LICENSE、DPA、数据驻留。

## 4. 坑与边界

- **混淆代理**：不要拿服务自身的高权限 token 替用户执行；按用户授权做 token 交换（RFC 8693）或每用户独立凭据，最小 scope。
- **Token 保管**：refresh token 加密存 KMS/Vault，按租户隔离；不进 prompt、不做日志；定期轮换；退出即撤销。
- **许可**：Nango ELv2 非 OSI；Composio/Arcade 开源核心与托管平台边界；商业 IdP 按量计费。
- **连续认证**：高风险操作（转账/删除/改权限）要二次认证或人工审批（D6）。
- **审计与合规**：日志脱敏、留存期限、访问控制；跨境用户的身份与凭据存放位置。
- **不要过度设计**：内部工具用应用内 RBAC + 少量自建 OAuth 即可；一开始就上完整零信任矩阵会拖慢交付。

## 5. 面试问答

**Q1：用户用 OAuth 授权 Agent 访问其 Google Drive，token 怎么管？**
A：授权时拿 OAuth 2.1（PKCE）的授权码换 access + refresh token，服务端加密存 KMS/Vault 并按用户/租户隔离；access token 短时使用，refresh 轮换；每次调用检查用户是否仍授权、scope 是否覆盖；撤销立即失效。Agent 的 prompt/日志里只出现文件元数据摘要，不出现 token。
- 追问：为什么不用一个服务账号访问所有人的 Drive？→ 越权与归因失效；用户看不到/撤不回；审计无法区分是谁的数据；合规不可接受。

**Q2：权限用 OPA 还是 OpenFGA？**
A：权限是「谁能对哪个资源做什么」且资源有共享关系（文档/项目/团队）→ OpenFGA 的 ReBAC 更自然；权限是「服务/接口级别的策略与合规规则」→ OPA 的 Rego 更合适。很多公司两者并用：OpenFGA 管资源关系，OPA 管 API/工具准入。
- 追问：两个都用会不会太复杂？→ 会：先从一个开始，按实际权限模型（角色 vs 关系）选一个，别一开始双写。

**Q3：自建 OAuth 还是直接用 Composio？**
A：接 1–3 个系统自建更透明（oauth4webapi + vault）；接几十个 SaaS、需要快速上线、能接受凭据经平台才用 Composio/Nango。选平台前看数据出域、凭据归属、导出与许可（Nango ELv2）；核心系统保留自建。
- 追问：工具权限如何在平台上控制？→ 平台侧按用户/连接配置 scope 与工具白名单，服务端仍要做一次授权判定（不能只信平台）。

## 6. 关联卡片

- 原理：[[01-Agent的身份模型]]、[[02-初始认证与授权]]、[[03-为什么需要连续认证]]、[[04-跨Agent的身份传递]]、[[05-凭据托管与密钥轮换]]、[[07-代表用户行事的权限边界]]、[[06-多租户隔离]]
- 同层：[[01-Agent身份与连接器全景]]、[[02-MCP与A2A选型-自建与托管]]
- 落地：[[05-高危操作的管控-资金重启删除]]、[[04-审批流与HITL的设计]]

## 待补 TODO

- [ ] 补 Keycloak + OPA/OpenFGA 的最小 docker-compose 验证
- [ ] 补 token 交换（RFC 8693）与撤销检查的流程时序图
- [ ] 核对 Composio/Nango/Arcade 2026 自托管与数据驻留能力（待核实）
