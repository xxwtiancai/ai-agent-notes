# MCP鉴权与OAuth对齐

> **一句话结论**：**stdio 靠进程边界（无网络鉴权）**，**Streamable HTTP 必须做鉴权** —— 规范向 **OAuth 2.x 体系对齐**：客户端持令牌访问 MCP Server（资源服务器），令牌带**受众（audience）与 scope**，并区分「授权服务器 / 资源服务器 / 资源元数据」；*（依据：MCP 规范 2025-03-26 引入 OAuth 授权框架，2025-06-18 进一步对齐资源服务器与元数据；具体条目以官方规范为准，访问日期 2026-12-18）*

- **深度**：★★
- **所属**：[[D7-工具与协议生态]] / 03-MCP协议实现
- **依赖**：[[05-MCP与FC的正交关系]]
- **后续**：[[07-MCP安全性设计]]、[[10-平台侧统一管理MCP]]

---

## 0. 这个问题在问什么

「MCP 怎么鉴权？OAuth 是怎么对齐的？本地和远程一样吗？」—— 标版本 + 说差异 + 说接口。

## 1. 核心框架

```
远程 MCP 的鉴权角色

  用户 ──授权──▶ 授权服务器（AS）──发 token──▶ Client
                                              │ Bearer token
                                              ▼
                                      MCP Server（资源服务器 RS）
                                      · 校验 token（签名 / 受众 / scope / 过期）
                                      · 按 scope 决定能调哪些工具

  本地 stdio：进程边界即安全边界（没有网络鉴权）；凭据靠宿主环境变量/文件
  远程 HTTP：必须 OAuth 类鉴权；不能只靠「网络可达 + 共享 secret」
```

**鉴权要点表**

| 要点 | 要求 | 不做的风险 |
|---|---|---|
| 令牌受众 | token 必须绑定此 MCP Server（audience） | 令牌被别的服务复用 |
| scope 最小化 | 只授该工具需要的 scope | 一个 token 通吃 |
| 校验方 | Server / 网关校验签名、过期、受众、scope | token 伪造或过期后仍可用 |
| 发现 | 客户端先查资源元数据 / 授权服务器（见规范版本） | 接入端硬编码 incompatible |
| 回调 | 授权码 + PKCE（OAuth 2.1 方向） | 授权码被截获 |
| 本地 | stdio 不引入 OAuth（无 HTTP 层） | 在本地硬套远程鉴权 |

**版本说明**：2025-03-26 版规范引入了基于 OAuth 的授权框架；2025-06-18 版继续收紧（如资源服务器语义、资源标识）—— **具体条款请对照规范原文**（本文标注为「待核实」处，发布前需核对）。

## 2. 最小模板

```python
def authorize_request(token: dict, server_aud: str, required_scope: str,
                      now: float) -> tuple[bool, str]:
    if token.get("expires_at", 0) <= now:
        return False, "token 已过期"
    if token.get("aud") != server_aud:
        return False, "受众不匹配"
    scopes = set(str(token.get("scope", "")).split())
    if required_scope not in scopes:
        return False, "缺少 scope"
    return True, "ok"

tok = {"aud": "mcp://orders.example.com", "scope": "orders.read", "expires_at": 1000}
assert authorize_request(tok, "mcp://orders.example.com", "orders.read", now=10) == (True, "ok")
assert authorize_request(tok, "mcp://other.example.com", "orders.read", now=10)[0] is False
assert authorize_request(tok, "mcp://orders.example.com", "orders.write", now=10)[0] is False
assert authorize_request(tok, "mcp://orders.example.com", "orders.read", now=2000)[0] is False
print("mcp oauth check ok")
```

## 3. 变体与权衡

| 方式 | 强度 | 适用 | 何时不用 |
|---|---|---|---|
| 无鉴权（仅内网） | 最低 | 纯本地 | 任何跨网络暴露 |
| 静态 API Key | 低 | 内部服务间 | 用户级授权 |
| **OAuth + scope + audience** | 高 | 远程 MCP（规范方向） | 本地 stdio |
| mTLS | 高 | 服务间 | 面向用户授权时缺 scope 语义 |

**选择判据**：**跨网络暴露的 MCP Server 必须 OAuth 类鉴权 + scope**；本地 stdio 用进程边界即可，别硬套。

## 4. 坑与边界

- ⚠️ **不标版本** —— 本子域禁止项；OAuth 对齐是逐版演进的。
- ⚠️ **只验签名不验受众与 scope** —— token 被别的服务复用。
- ⚠️ **本地 stdio 也套 OAuth** —— 过度设计，且本地没 HTTP 层。
- ⚠️ **把用户授权与工具权限混为一谈** —— 工具级授权模型归 D6 · 03；本卡只讲传输层令牌校验。
- **边界**：授权模型 / 最小权限见 D6 · 03；凭据托管见 D6 · 04（05 卡）；audit 见 D6 · 07。

## 5. 面试问答

**Q：MCP 的鉴权怎么做？和 OAuth 怎么对齐？**

**A**：本地 stdio 不涉及网络鉴权，靠进程边界与宿主环境；远程 Streamable HTTP 必须鉴权，规范从 2025-03-26 版开始对齐 OAuth 授权框架，2025-06-18 版继续收紧资源服务器相关语义。做法是：授权服务器发 token，MCP Server 作为资源服务器校验签名、过期、受众和 scope，并按 scope 决定能调哪些工具；客户端用授权码 + PKCE。每处都标规范版本，具体条款以官方原文为准。

> **追问**：为什么只校验签名不够？
> **A**：签名只证明 token 是真的，不证明它是发给「本服务」的、也不证明它有权调「这个工具」。必须校验 audience 绑定服务、scope 绑定能力，并校验过期。

## 6. 关联卡片

- [[05-MCP与FC的正交关系]]
- [[07-MCP安全性设计]]
- [[10-平台侧统一管理MCP]]
- 协作：D6 · 03 权限模型、D6 · 04 凭据托管

## 待补 TODO

- [ ] 核对 2025-06-18 / 2026 规范中的 OAuth 条款号与原文表述
- [ ] 补资源元数据发现（Protected Resource Metadata）的最小示例（标版本）
