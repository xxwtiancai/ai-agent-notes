# 平台侧统一管理MCP

> **一句话结论**：接的 MCP Server 一多，**分散管理就是灾难** —— 平台要统一做**注册、权限、版本、审计、配额**五件事：**注册表（谁接了什么）+ 授权矩阵（谁能调哪个工具）+ 版本锁定 + 审计 + 限流配额**；权限模型归 D6。

- **深度**：★★
- **所属**：[[D7-工具与协议生态]] / 03-MCP协议实现
- **依赖**：[[07-MCP安全性设计]]
- **后续**：[[10-大规模工具集治理-检索分层权限]] 全链

---

## 0. 这个问题在问什么

「公司里几十个 MCP Server 怎么管？」—— 只列需求不够，要给**设计要点**。

## 1. 核心框架

```
平台侧统一管理（五件事）

  ① 注册表    Server 名 / 地址 / 传输 / 版本 / 负责人 / 状态（启用/灰度/下线）
  ② 授权矩阵  (租户/角色) × (Server) × (工具) 三级白名单（授权模型归 D6 · 03）
  ③ 版本管理  锁定规范版本与 Server 版本；升级走灰度；不兼容要标注
  ④ 审计      谁在何时调了哪个 Server 的哪个工具、结果如何（字段归 D6 · 07）
  ⑤ 配额限流  按租户 / Server / 工具限流，防一个 Server 拖垮全部

  接入流程：申请 → 安全评审（清单见 07）→ 注册 → 配置授权 → 灰度 → 全量
```

**设计要点**

| 能力 | 设计要点 | 常见坑 |
|---|---|---|
| 注册表 | 单一事实来源；Server 描述 + 负责人 + 状态 | 表格管理、无 owner |
| 授权矩阵 | 默认拒绝；按工具授权；变更留痕 | 按 Server 全量放开 |
| 版本管理 | 规范版本 + Server 版本双锁定 | 悄悄升级导致 schema 变 |
| 审计 | 调用即记；拒绝也记 | 只记成功 |
| 配额 | 分层限流（租户 / Server / 工具） | 无限流，单点拖垮 |
| 健康检查 | 连接探测 + 超时熔断（见 07 · 03） | 挂了才发现 |

## 2. 最小模板

```python
REGISTRY = {
    "kb-server": {"transport": "stdio", "spec": "2025-06-18", "version": "1.2.0",
                  "owner": "doc-team", "status": "active",
                  "tools": ["search_docs", "get_doc"]},
    "orders-server": {"transport": "streamable_http", "spec": "2025-06-18", "version": "0.9.1",
                      "owner": "order-team", "status": "active",
                      "tools": ["search_orders"]},
}

def can_register(name: str, spec: str) -> bool:
    return name not in REGISTRY and spec >= "2025-03-26"

def enabled_tools(server: str, allowed: dict) -> list[str]:
    if REGISTRY.get(server, {}).get("status") != "active":
        return []
    return [t for t in allowed.get(server, []) if t in REGISTRY[server]["tools"]]

ALLOW = {"kb-server": ["search_docs"], "orders-server": ["search_orders", "delete_order"]}
assert enabled_tools("kb-server", ALLOW) == ["search_docs"]          # 未登记的工具被滤掉
assert can_register("new-server", "2025-06-18") is True
assert can_register("kb-server", "2025-06-18") is False              # 重名拒绝
print(enabled_tools("orders-server", ALLOW))
```

## 3. 变体与权衡

| 方案 | 治理能力 | 成本 | 何时用 |
|---|---|---|---|
| 分散配置（每个应用自己接） | 无 | 低 | 1–2 个内部工具 |
| **平台统一网关** | 高 | 中 | 多团队 / 多租户 |
| 网关 + 服务网格级隔离 | 最高 | 高 | 强合规 |

**选择判据**：**MCP Server 超过 3 个或跨团队时就应该上注册表**，否则授权与审计无法收敛。

## 4. 坑与边界

- ⚠️ **只列需求不给设计** —— 施工图常见错误；要给出注册表 / 授权矩阵 / 流程。
- ⚠️ **越界定义授权模型** —— 授权模型归 D6 · 03；平台只做矩阵落库与执行。
- ⚠️ **注册表没有 owner 和状态** —— 僵尸 Server 永远在线。
- ⚠️ **限流缺失** —— 一个 Server 慢调用拖垮整个平台。
- **边界**：安全清单见 [[07-MCP安全性设计]]；治理的检索/分层见 [[02-工具检索与动态加载]]。

## 5. 面试问答

**Q：平台上有几十个 MCP Server，怎么统一管理？**

**A**：五件事：注册表（Server 名、传输、规范版本、Server 版本、负责人、状态）；授权矩阵按租户 × Server × 工具三级白名单，默认拒绝；版本管理双锁定规范版本与 Server 版本，升级走灰度；审计调用与拒绝都要记；配额限流按租户 / Server / 工具分层。接入有流程：申请 → 安全评审（MCP 安全五大项）→ 注册 → 配授权 → 灰度 → 全量。权限模型本身归 D6，平台侧负责落地。

> **追问**：不统一管会怎样？
> **A**：三个后果：授权散落各应用，没人能回答「谁能调 delete 工具」；审计断裂，出事拼不起链路；升级无版本约束，某个 Server 悄悄改了 schema 导致所有宿主同时挂。

## 6. 关联卡片

- [[07-MCP安全性设计]]
- [[10-平台侧统一管理MCP]]
- [[03-工具分层与分组]]
- 协作：D6 · 03 权限模型

## 待补 TODO

- [ ] 补「MCP 网关」的架构图（请求经网关到 Server）
- [ ] 补灰度发布的版本兼容性检查要点
