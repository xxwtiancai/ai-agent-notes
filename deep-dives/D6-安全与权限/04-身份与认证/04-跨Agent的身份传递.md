# 跨 Agent 的身份传递

> **一句话结论**：Agent 调 Agent **不能把原令牌原样转发** —— 要用**委托链 + 令牌交换**，且**权限必须衰减**：范围取子集、有效期不延长、层数受限、每一跳可追溯、可级联撤销。

- **深度**：★★
- **所属**：[[D6-安全与权限]] / 04-身份与认证
- **依赖**：[[03-为什么需要连续认证]]
- **后续**：[[05-凭据托管与密钥轮换]]、[[06-多租户隔离]]

---

## 0. 这个问题在问什么

「A Agent 把任务交给 B Agent 时，身份和权限怎么带过去？」—— 核心原则：**代理链上权限只能缩不能长**。

## 1. 核心框架

```
委托链（Delegation Chain）

  用户 ──(授权子集)──▶ Agent A ──(交换为子集)──▶ Agent B ──▶ 工具

  规则（四条）
  ① 范围只减不增：B 的 scopes ⊆ A 的 scopes
  ② 期限不延长：   B 的过期时间 ≤ A 的过期时间
  ③ 层数上限：     委托链跳数有上限（如 ≤ 3），防止无限传播
  ④ 可追溯 + 可撤销：每跳留痕；撤销 A 时 B、C 同步失效

  传递方式
    · 委托链令牌（delegation chain token）：声明「谁委派给谁」
    · 令牌交换（token exchange）：A 拿自己的令牌换 B 的受限令牌
    · 共享身份：❌ 反模式 —— 无法归因、权限不衰减
```

**风险对照**

| 做法 | 权限是否衰减 | 可归因 | 风险 |
|---|---|---|---|
| 共享同一 token | 否 | 否 | 完全失控 |
| 原样转发 token | 否 | 部分 | 子 Agent 越权 |
| 令牌交换（子集） | 是 | 是 | 低（推荐） |
| 委托链令牌 | 是 | 是（全链路） | 低（推荐） |

## 2. 最小模板

```python
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Cap:
    subject: str
    scopes: frozenset[str]
    expires_at: float
    hop: int = 0

def delegate(parent: Cap, child: str, want: set[str], now: float,
             ttl: float = 600, max_hop: int = 3) -> Cap:
    if parent.hop >= max_hop:
        raise PermissionError("委托链超层数上限")
    if parent.expires_at <= now:
        raise PermissionError("父凭据已过期")
    scopes = frozenset(want) & parent.scopes          # 只减不增
    if not scopes:
        raise PermissionError("子集为空，拒绝签发")
    return Cap(subject=child, scopes=scopes,
               expires_at=min(now + ttl, parent.expires_at), hop=parent.hop + 1)

root = Cap("user:u1", frozenset({"read:orders", "refund"}), expires_at=1000)
child = delegate(root, "agent:b", {"read:orders", "delete"}, now=100, ttl=500)
assert child.scopes == frozenset({"read:orders"})        # delete 被削减
assert child.expires_at <= root.expires_at
assert child.hop == 1
try:
    delegate(root, "agent:b", {"delete"}, now=100)
except PermissionError:
    pass
print("delegation ok", child)
```

## 3. 变体与权衡

| 方式 | 强度 | 代价 | 何时不用 |
|---|---|---|---|
| 共享身份 | 无 | — | **任何场景** |
| 原样转发 | 低 | 便宜 | **不要用** |
| 令牌交换（子集） | 中高 | 要做交换端点 | 单 Agent 场景 |
| 带链声明 | 高（可审计） | 每跳要验签 | 低延迟要求 |
| 每跳重新走用户授权 | 最高 | 体验极差 | 仅极高危动作 |

**选择判据**：**「子 Agent 能不能比父 Agent 做更多的事？」** —— 能就说明传递设计不安全。

## 4. 坑与边界

- ⚠️ **权限不衰减** —— 施工图禁止项；子集是铁律。
- ⚠️ **没有层数上限** —— 委托链可以无限拉长导致权限传播失控。
- ⚠️ **撤销不级联** —— 父级被吊销，子级还活着。
- ⚠️ **共享身份** —— 无法归因、审计失效。
- **边界**：多 Agent 的系统级隔离策略归 D8 · 04；本卡定**身份传递与权限衰减要求**。

## 5. 面试问答

**Q：多 Agent 场景下，权限怎么传递才安全？**

**A**：用委托链 + 令牌交换，四条铁律：范围只减不增（子集）、期限不延长、委托层数有上限、每跳可追溯且可级联撤销。禁止共享同一 token 或原样转发。上级被吊销时下游同步失效。具体到实现，多 Agent 的系统级隔离策略在 D8，但「权限必须衰减」是 D6 定死的原则。

> **追问**：子 Agent 要调用一个父 Agent 没有的工具怎么办？
> **答**：不能从父 Agent「借」，只能回到用户或系统侧显式重新授权（step-up / re-consent），再签发新的 capability；借道传递会破坏衰减原则。

## 6. 关联卡片

- [[03-为什么需要连续认证]]
- [[05-凭据托管与密钥轮换]]
- [[06-多租户隔离]]
- 协作：D8 · 04 多 Agent 隔离

## 待补 TODO

- [ ] 补 D8 · 04 的接口链接
- [ ] 补「令牌交换」的最小请求字段示例
