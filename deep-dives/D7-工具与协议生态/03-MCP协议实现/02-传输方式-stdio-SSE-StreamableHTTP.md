# 传输方式-stdio-SSE-StreamableHTTP

> **一句话结论**：**stdio** 用于本地进程（最简单，不走网络）；**Streamable HTTP** 是远程传输的当前标准（单端点 + 可选 SSE 流）；**HTTP+SSE** 是旧方案、已被 Streamable HTTP 取代（2025-03-26 版起）。*（依据：MCP 规范 2025-03-26 / 2025-06-18，访问日期 2026-12-18；以官方规范为准）*

- **深度**：★★★
- **所属**：[[D7-工具与协议生态]] / 03-MCP协议实现
- **依赖**：[[01-三种原语-tools-resources-prompts]]
- **后续**：[[03-写一个MCP-Server]]、[[06-MCP鉴权与OAuth对齐]]

---

## 0. 这个问题在问什么

「MCP 怎么传消息？stdio、SSE、Streamable HTTP 怎么选？」—— 面试常考，且**旧 SSE 与新的 Streamable HTTP 容易混淆**。

## 1. 核心框架

```
传输决定「消息怎么走」

  stdio            客户端 fork 子进程；stdin/stdout 逐行 JSON-RPC
                   适合本地工具 / 本地 CLI；简单、无网络鉴权
  Streamable HTTP  单端点（如 /mcp）接收 POST；
                   需要服务端推送时用 SSE 流（同一端点的 streamable 响应）
                   适合远程服务；可水平扩展；支持会话 ID
  HTTP+SSE（旧）    GET 开 SSE 长连接 + POST 发消息，两个端点
                   2025-03-26 版后被 Streamable HTTP 取代，仍被旧实现在用
```

**传输对照表**

| 维度 | stdio | Streamable HTTP | HTTP+SSE（旧） |
|---|---|---|---|
| 适用场景 | 本地进程 / CLI 工具 | 远程服务 / 多客户端 | 历史实现兼容 |
| 部署形态 | 同机子进程 | 独立 HTTP 服务 | 独立 HTTP 服务 |
| 连接 | 长生命周期进程管道 | 请求-响应 + 按需 SSE | 长连接 SSE + POST |
| 鉴权 | 靠进程边界（无网络鉴权） | 可带 OAuth / Bearer（见 06 卡） | 同旧模式 |
| 多客户端 | 基本一进程一客户端 | 需要 session 管理 | 弱 |
| 何时不用 | 需要远程 / 多租户 | 需要纯本地零配置 | 新实现不要再选 |

**选型决策**

```
要不要跨机器 / 跨网络？
  否 → stdio（最简单）
  是 → Streamable HTTP
        └ 需要服务端主动推送进度/日志？→ 用可选的 SSE 流（同一端点）
旧客户端只支持 SSE？→ 才保留 HTTP+SSE（兼容层，标注待迁移）
```

## 2. 最小模板

```python
def choose_transport(remote: bool, legacy_client: bool, needs_push: bool) -> str:
    if not remote:
        return "stdio"
    if legacy_client:
        return "http+sse (legacy, migrate)"
    return "streamable_http" + ("+sse" if needs_push else "")

assert choose_transport(False, False, False) == "stdio"
assert choose_transport(True, False, False) == "streamable_http"
assert choose_transport(True, False, True) == "streamable_http+sse"
assert choose_transport(True, True, False).startswith("http+sse")
print(choose_transport(True, False, True))
```

## 3. 变体与权衡

| 方案 | 延迟 | 部署复杂度 | 粒度 | 何时用 |
|---|---|---|---|---|
| stdio | 最低 | 最低 | 本地 | 本地工具 / IDE 插件 |
| Streamable HTTP | 中 | 中 | 远程 | 云服务 / 多租户 |
| HTTP+SSE | 中 | 中 | 远程 | 仅兼容旧客户端 |

**选择判据**：**同一机就跑 stdio，跨机器就 Streamable HTTP** —— 不要为了"看起来现代"把本地工具做成 HTTP 服务。

## 4. 坑与边界

- ⚠️ **只讲 stdio** —— 施工图常见错误；必须覆盖三种，并说明 SSE 已被取代。
- ⚠️ **不标规范版本** —— Streamable HTTP 是 2025-03-26 版引入的，标清楚。
- ⚠️ **把旧 SSE 当推荐方案** —— 新实现不要选；只在兼容旧客户端时保留。
- ⚠️ **stdio 忘记日志走 stderr** —— stdout 是协议通道，日志写 stdout 会破坏协议。
- **边界**：鉴权细节见 [[06-MCP鉴权与OAuth对齐]]；Server 实现见 [[03-写一个MCP-Server]]。

## 5. 面试问答

**Q：MCP 的传输方式有哪些？怎么选？**

**A**：三种：stdio —— 客户端把 Server 当子进程，stdin/stdout 走 JSON-RPC，本地工具首选，最简单；Streamable HTTP —— 远程标准，单端点接收 POST，需要服务端推送时在同端点上用 SSE 流，可加 OAuth 鉴权；HTTP+SSE —— 旧方案（两个端点），2025-03-26 版规范后被 Streamable HTTP 取代，只留给旧客户端兼容。选型看是否跨机器：本地 stdio，远程 Streamable HTTP。

> **追问**：stdio 模式有什么坑？
> **A**：stdout 必须只用来传协议消息，日志要写 stderr，否则会打断 JSON-RPC；另外进程生命周期归客户端管，要处理退出与重连；而且 stdio 没有网络层鉴权，安全边界就是进程权限。

## 6. 关联卡片

- [[01-三种原语-tools-resources-prompts]]
- [[03-写一个MCP-Server]]
- [[06-MCP鉴权与OAuth对齐]]
- [[10-平台侧统一管理MCP]]

## 待补 TODO

- [ ] 核对 2026 规范对传输章节的更新（标版本）
- [ ] 补 Streamable HTTP 的会话（session id）细节要求
