# AI 网关选型-统一API与成本

> **一句话结论**：**先问要不要自托管**：要 → 默认 **LiteLLM**（生态全、虚拟 Key/预算/限流/回退）；QPS 高或要低延迟 → **Bifrost**（Apache-2.0）/ **Portkey Gateway**（MIT）；已有 K8s/Kong → 用 **Envoy/Kong AI 网关**；国内生态 → **new-api**（AGPL）或 **one-api**（MIT，较旧）；不要自运维 → **OpenRouter** 等。**路由与缓存是网关之上的策略层，先有评测与兜底再开。**

- **深度**：★
- **所属**：industry / 10-模型网关与路由
- **依赖**：[[01-AI网关全景-代理网关与路由]]、[[01-大小模型分工-大模型规划小模型执行]]
- **后续**：[[04-路由错误的代价与兜底]]

---

## 0. 这个问题在问什么

「你们多模型调用怎么管？网关用 LiteLLM 会不会性能不行？路由能省多少？」—— 需要给出「**需求 → 形态 → 项目 → 验证**」的选型路径，并说清网关的运维/安全/单点代价与路由的收益边界。

## 1. 核心框架

```
AI 网关选型漏斗

① 必须自托管吗？  否 → OpenRouter / Cloudflare AI Gateway（接受出域、按量计费）
      ↓ 是
② 已有网关/平台？  Kong/Envoy/K8s → 用其 AI 插件（治理统一、鉴权限流复用）
      ↓ 否
③ 生态与团队？     国内模型/中文 → new-api（AGPL）或 one-api（MIT·较旧）
                  通用 → LiteLLM（生态最全） / Portkey Gateway / Bifrost（高性能）
      ↓
④ 高频需求？       预算/虚拟 Key/限流 → LiteLLM
                  路由/护栏/企业治理 → Portkey / Kong EE
                  极致性能 → Bifrost / Portkey Gateway
      ↓
⑤ 验证 网关自身 p95 增量 · 流式/工具调用兼容 · 回退生效 · 成本归集准确 · HA 故障切换 · 日志脱敏
```

**能力对照（自托管主力）**

| 能力 | LiteLLM | Portkey Gateway | Bifrost | Kong AI | Envoy AI | new-api |
|---|---|---|---|---|---|---|
| OpenAI 兼容 / 供应商数 | **最多** | 多 | 多 | 多（插件） | 多 | 国内为主 |
| 虚拟 Key / 预算 | ✅ | 部分（云版强） | 基础 | 企业版 | K8s 策略 | ✅ |
| 回退/负载均衡 | ✅ | ✅ | ✅ | 插件 | ✅ | 渠道轮询 |
| 语义缓存 | ✅ | ✅ | ✅ | 插件/企业 | 外部 | 否 |
| 护栏/内容安全 | 集成外部 | ✅ | 部分 | 插件/企业 | 外部 | 否 |
| 语言/性能 | Python（需多实例） | TS | **Go** | Lua/Go | Go | Go |
| 许可 | MIT + EE 目录 | MIT | Apache-2.0 | Apache-2.0 + EE | Apache-2.0 | **AGPL-3.0** |
| 何时不用 | 极高 QPS 未压测 | 要完全免费的全套治理 | 要最庞大生态 | 没有 Kong 运维 | 没有 K8s/Envoy | 不能接受 AGPL |

## 2. 最小模板

```python
def choose_gateway(*, self_host: bool = True, need_budget_keys: bool = True,
                   need_high_perf: bool = False, cn_ecosystem: bool = False,
                   accept_agpl: bool = False, has_k8s_gateway: bool = False,
                   qps: str = "low") -> str:
    """
    qps: low | medium | high
    返回推荐方案（含关键理由）
    """
    if not self_host:
        return "openrouter（托管，多模型/回退免运维；接受出域与按量计费）或 cloudflare-ai-gateway"
    if has_k8s_gateway:
        return "Envoy AI Gateway / Kong AI Gateway（复用现有鉴权/限流/可观测）"
    if cn_ecosystem:
        return "new-api（AGPL-3.0，国内模型全）" if accept_agpl else "one-api（MIT，但迭代放缓，需评估维护）"
    if need_high_perf or qps in ("medium", "high"):
        return "bifrost（Go，Apache-2.0）或 portkey-gateway（MIT），压测后定"
    if need_budget_keys:
        return "litellm（proxy：虚拟 Key/预算/限流/回退生态最全）"
    return "portkey-gateway 或 litellm（单供应商小流量可直连 SDK）"


assert choose_gateway(self_host=False).startswith("openrouter")
assert choose_gateway(has_k8s_gateway=True).startswith("Envoy AI Gateway")
assert choose_gateway(cn_ecosystem=True, accept_agpl=True).startswith("new-api")
assert choose_gateway(cn_ecosystem=True, accept_agpl=False).startswith("one-api")
assert choose_gateway(qps="high").startswith("bifrost")
assert choose_gateway(need_budget_keys=True).startswith("litellm")
print(choose_gateway(self_host=True, need_budget_keys=True, qps="low"))
```

## 3. 变体与权衡

| 组合 | 适用 | 优点 | 代价 | 何时不用 |
|---|---|---|---|---|
| LiteLLM 自托管 | 多供应商、要预算/虚拟 Key/审计 | 功能全、社区大、SDK 可嵌入 | Python 性能、配置复杂、单点需 HA | 单模型小流量 |
| Bifrost / Portkey Gateway | 高吞吐、低延迟网关需求 | Go/TS 性能好、回退/缓存/路由齐 | 生态小于 LiteLLM、部分企业能力付费 | 需要最全供应商适配 |
| 现有 Kong/Envoy | 已有 API 网关体系 | 治理统一、鉴权/限流/审计复用 | 重、AI 特性受插件限制 | 无相关运维 |
| new-api / one-api | 国内模型接入、分发/计费 | 中文生态、部署简单 | AGPL（new-api）/迭代慢（one-api）、架构单机 | 海外合规/深度定制 |
| OpenRouter 等托管 | 快速上手、免运维 | 模型全、回退开箱 | 出域、加价/费用、单点 | 数据敏感、要求自托管 |
| 网关 + 路由策略 | 成本优化 | 可量化省钱 | 需要评测/兜底/线上监控 | 没评测、强一致任务 |

**网关 POC 验收清单**

1. 延迟增量：同请求直连 vs 经网关的 p50/p95（流式要测首 token 与整体）。
2. 兼容性：工具调用/parallel tool calls、多模态、reasoning/缓存字段、错误码映射。
3. 可靠性：主供应商超时/5xx 时回退是否生效、重试是否幂等、网关多副本故障切换。
4. 成本与审计：花费归集到租户/任务是否准确；日志是否脱敏；留存期限。
5. 安全：Key 不下发给客户端；管理面鉴权；模型白名单/区域限制。

## 4. 坑与边界

- **网关单点**：所有请求经它，故障即全站不可用；必须多实例、健康检查、超时、降级直连。
- **流式与工具调用兼容**：OpenAI 兼容层在流式工具调用、reasoning 字段、缓存命中字段上常出差异；要建兼容性测试。
- **日志与隐私**：网关会看到全部 prompt/输出；做脱敏、字段裁剪、留存期和访问控制。
- **许可**：new-api AGPL-3.0；LiteLLM 有 `enterprise/` 商业目录；Kong/Portkey 的高级能力部分在企业版。
- **路由收益**：路由错误导致质量下降、回退到强模型反而更贵；必须用评测集与线上指标验证（D9）。
- **状态**：TensorZero 已归档、one-api 停在 2026-01；别选无维护项目做核心链路。

## 5. 面试问答

**Q1：LiteLLM 在你们流量下能撑住吗？**
A：LiteLLM 是无状态代理，可以水平扩副本 + 连接池；但 Python 单实例吞吐有限，需要压测 p95 与 CPU/内存，并设超时与回退。如果 QPS 高且延迟敏感，考虑 Bifrost/Portkey Gateway 或把网关放到 Envoy/Kong 前。
- 追问：网关挂了怎么办？→ 多副本 + 前置 LB + 健康检查；关键业务保留直连逃生开关；超时预算小于上游超时。

**Q2：为什么不在代码里直接调不同厂商 SDK，非要网关？**
A：少厂商/小流量可以直接调；当需要统一预算/限流/审计/回退、或要换模型不改业务代码时网关才值得。网关增加延迟与运维成本，必须有明确收益（多供应商/合规/成本可视）。
- 追问：引入网关后怎么避免被它锁住？→ 应用只依赖 OpenAI 兼容协议；网关配置与日志可导出；保留丢失网关时的直连方案。

**Q3：怎么用网关省钱又不掉质量？**
A：先做成本归因（哪个环节/模型最贵，见 D9），再选杠杆：缓存确定性结果（注意污染，见 04 缓存卡）、小模型做分类/抽取/路由、大模型只做规划与难题；每次改动跑同一评测集验证质量没降，再算净收益。
- 追问：语义缓存会不会答错？→ 会：按场景分桶/加租户与时效键、设置相似度阈值、对高敏与实时数据禁用缓存。

## 6. 关联卡片

- 原理：[[01-大小模型分工-大模型规划小模型执行]]、[[04-路由错误的代价与兜底]]、[[02-路由判据-不止置信度]]、[[06-路由的评测方法]]
- 同层：[[01-AI网关全景-代理网关与路由]]、[[01-可观测生态全景-追踪平台与标准]]、[[02-可观测选型-OpenTelemetry为轴]]
- 落地：[[01-prompt-cache的原理与命中条件]]、[[02-语义缓存的适用与失效]]

## 待补 TODO

- [ ] 补 LiteLLM / Bifrost / Portkey Gateway 的延迟与吞吐压测脚本
- [ ] 补网关日志脱敏的最小字段清单
- [ ] 核对 Kong AI Gateway / Envoy AI Gateway 2026 功能与许可边界（待核实）
