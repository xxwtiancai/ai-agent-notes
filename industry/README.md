# industry · 行业生态与选型笔记

> `docs/` 回答「Agent 由什么组成」，`deep-dives/` 回答「怎么做到生产级」，**这一层回答「用什么做、谁在做、怎么选」**。
> 只写三类内容：**项目地图 + 各方案的优势与代价 + 选型判据**。原理不重写，回链深潜卡。

> **完成状态**：15 个赛道 × 2 张卡（`01-…全景` + `02-…选型`）共 **30 张**已全部写完；项目元数据与状态核对截至 **2026-12-18**（GitHub API）。
> **季度刷新**：见 [REFRESH-checklist.md](REFRESH-checklist.md)（由 `scripts/industry_refresh.py` 生成）。

---

## 1. 为什么单独开一层

懂原理 ≠ 会选型。工作与面试里真正被问的是：

- 「你们的沙箱用 Firecracker、gVisor 还是 E2B？」「为什么不用 Docker？」
- 「评测用 Promptfoo、DeepEval 还是 Inspect？基准为什么不能当验收？」
- 「可观测上 Langfuse 还是 LangSmith？数据放哪？换工具要重写埋点吗？」
- 「MCP 服务器自己写还是用 FastMCP？网关要不要上？」

这些问题的答案 = **生态地图 + trade-off + 许可证/锁定风险**，而且**时效性极强**。2025–2026 年就发生了：

- AutoGen 归档 → Microsoft Agent Framework 接棒
- TGI 进入维护模式 → 官方建议 vLLM / SGLang
- Daytona 核心开发转私有、原仓库归档
- Langfuse 被 ClickHouse 收购、Promptfoo 被 OpenAI 收购、Helicone 并入 Mintlify、Traceloop 并入 ServiceNow、Humanloop 平台关停
- Flowise、TensorZero、docker/mcp-gateway 等仓库归档；MCP 项目整体捐赠给 Linux 基金会下的 AAIF

所以本层每条都标「数据日期」，并要求选型时**先看状态再看 star**。

## 2. 每个赛道统一回答三问

1. **谁在做**：哪些公司/组织开源了什么、许可证是什么、现在还在维护吗？
2. **优势是什么**：相对谁、在哪个维度（隔离/性能/生态/成本/合规）、代价是什么？
3. **怎么选**：硬约束 → 场景 → 成本 → 验证；以及**什么情况下不要选它**。

## 3. 赛道总表（15 个）

| # | 赛道 | 对应深潜 | 一句话选型结论 |
|---|---|---|---|
| 01 | [沙箱与代码执行](01-沙箱与代码执行/) | D6·05 / D2·05 / D10·01 | 不可信模型/用户代码用 microVM 起步（Firecracker/Kata/gVisor 或 E2B/Cloudflare/Vercel）；可控脚本才退到容器/进程 |
| 02 | [Agent 编排框架](02-Agent编排框架/) | D2 / D8 / M08 | 要持久状态图选 LangGraph 类图式；要轻量移交选 OpenAI Agents SDK / Claude Agent SDK；生产避免锁死在低代码里 |
| 03 | [评测框架与基准](03-评测框架与基准/) | D3 / M09 | 业务验收用自建任务集 + Promptfoo/DeepEval；Inspect 适合深度评测；公开基准只用来定位能力 |
| 04 | [可观测与 Tracing](04-可观测与Tracing/) | D4 | 以 OpenTelemetry GenAI 语义约定为轴埋点；后端优先能自托管的（Langfuse/Opik），警惕并购带来的路线变化 |
| 05 | [记忆层](05-记忆层/) | D1 | 先按 D1 原理自建（写入策略 + 结构化存储 + 检索）；要托管再评估 Mem0/Zep/Letta，别把记忆做成不可迁移的 SaaS 单点 |
| 06 | [RAG 检索与向量库](06-RAG检索与向量库/) | M06 / D5 | 已有 Postgres 先 pgvector；规模与过滤选 Qdrant/Milvus；本地嵌入 LanceDB/Chroma；全文+向量混合看 OpenSearch/Meilisearch |
| 07 | [文档解析与网页采集](07-文档解析与网页采集/) | M06 | PDF→Markdown 实测 Docling / MinerU / Marker；网页抓取 Crawl4AI / Firecrawl（注意 AGPL 与反爬） |
| 08 | [浏览器自动化与计算机使用](08-浏览器自动化与计算机使用/) | D7·08 / D10·02 | 确定性流程 Playwright/Puppeteer；自然语言探索 Stagehand/Browser Use；规模托管 Steel/Browserbase；注意 ToS 与反爬 |
| 09 | [护栏与内容安全](09-护栏与内容安全/) | D6·02 / D6·03 / D3 | 分层：模型护栏（Llama Guard/Granite Guardian）+ 规则引擎（NeMo/Guardrails AI）+ PII（Presidio）+ 红队（Garak/PyRIT） |
| 10 | [模型网关与路由](10-模型网关与路由/) | D9·01 / D9·02 | 多供应商统一接入选 LiteLLM / Portkey / Kong；国内 one-api / new-api；路由省钱的收益要覆盖误判与兜底成本 |
| 11 | [推理服务与部署](11-推理服务与部署/) | D9·06 | 自托管 GPU 吞吐选 vLLM / SGLang；本地与边缘 llama.cpp / Ollama；API 云优先，自建看利用率盈亏平衡 |
| 12 | [微调与 Agentic RL 训练](12-微调与AgenticRL训练/) | D11 | SFT/DPO 用 TRL / LLaMA-Factory / ms-swift / Unsloth；Agentic RL 看 verl / Agent Lightning / OpenRLHF / SkyRL；先评测再训练 |
| 13 | [MCP 与 Agent 互操作协议](13-MCP与Agent互操作协议/) | D7·03 / D7·06 | 写 MCP Server 用 FastMCP 或官方 SDK；多 Server 上网关/Registry；跨组织 Agent 协作看 A2A |
| 14 | [工作流与 Agent 平台](14-工作流与Agent平台/) | D8 / M08 | 内部自动化/快速验证可用 n8n / Dify / Coze；关键生产链路用代码框架 + 持久执行（Temporal / Trigger.dev / Inngest） |
| 15 | [Agent 身份、授权与连接器](15-Agent身份授权与连接器/) | D6·04 / D7·03 | 连接器与 OAuth 托管看 Composio / Arcade / Nango（注意 Nango ELv2）；授权策略 OPA / Cedar / OpenFGA；最小权限 + 凭据托管 |

> 每格 2 张卡：`01-…全景`（谁在做、项目表、状态与许可证）+ `02-…选型`（对比矩阵、决策漏斗、可运行判据、何时不用）。

## 4. 选型方法论：五步漏斗

```
① 硬约束过滤   许可证 / 合规（数据出境、等保、审计） / 部署形态（云、私有化、离线）
      ↓ 剩下的才进入比较
② 安全边界     隔离级别 / 权限模型 / 审计留存 / 供应链（依赖数量、维护状态）
      ↓
③ 接口与生态   协议标准（MCP、OTel、OpenAI 兼容）/ SDK 语言 / 社区活跃 / 可替换性
      ↓
④ 总成本       人力运维 > 软件许可；按墙钟 vs 按 CPU 计费；空闲、存储、出口流量；迁移成本
      ↓
⑤ 两周 POC     用你自己的 20 条真实任务跑通；测失败率、p95、单任务成本；再谈商务
```

**六条反模式**

1. **按 star 选**：star 高 ≠ 适合你；归档/转闭源/被收购会随时改变路线（见 §1）。
2. **只看 benchmark**：厂商 benchmark 的提示词、重试、工具集与你的场景不同；冷启动「返回 sandbox 对象」≠「执行第一条命令」。
3. **把 source-available 当开源**：Elastic License 2.0、SSPL、BSL、fair-code、open-core 都不是 OSI 开源，商用/托管前先看 LICENSE。
4. **只看单价不看总成本**：空闲计费、存储、出口流量、运维人力、HR 招聘成本都要计入。
5. **没有退出方案**：数据导不出、追踪格式私有、prompt 资产锁在平台里。
6. **相信「零风险」**：隔离是一叠防线（计算边界 + 网络 + DNS + 凭据 + 审批），不是勾一个组件。

## 5. 许可证速查（写卡片时对照）

| 类型 | 常见代表 | 商用/自托管 | 关键注意 |
|---|---|---|---|
| 宽松（OSI） | MIT / Apache-2.0 / BSD-3-Clause | 自由 | 保留版权与许可证声明；Apache 含专利授权 |
| 弱著佐权 | MPL-2.0 / LGPL-2.1+ | 基本自由 | 修改后的文件需开源；动态链接边界要看清 |
| 强著佐权 | GPL-3.0 | 分发即触发 | SaaS 不触发，但分发客户端/镜像时要开放源码 |
| 网络著佐权 | AGPL-3.0 | 网络服务也触发 | 提供网络访问即需提供源码（Firecrawl、Skyvern、new-api） |
| 源码可用 | Elastic-2.0 / SSPL-1.0 / BSL | 受限 | 不能转售/做托管服务；不是 OSI 开源（Nango、Phoenix、Inngest） |
| 公平代码 | n8n Sustainable Use License | 自用可以 | 不能拿来做竞争性托管服务 |
| 开放核心 | MIT/Apache + `ee/` 目录 | 核心自由 | 企业功能闭源（Langfuse、Mastra、OpenLLMetry 类） |
| 修改版开源 | Dify（modified Apache-2.0） | 受限条款 | 禁止去 logo / 多租户限制等，逐条读 |
| 模型/社区许可 | Llama License、CC-BY-4.0 | 受限/需署名 | 模型权重与仓库代码许可证可能不同（PurpleLlama / OmniParser） |
| 商业闭源 | 多数云厂商沙箱、托管 SaaS | 按合同 | 看数据流向、SLA、锁定与出口 |

## 6. 和另外两层怎么配合

| 层 | 回答的问题 | 读法 |
|---|---|---|
| `docs/` | 是什么、怎么手写最小可用 | 建立骨架 |
| `deep-dives/` | 为什么这么做、怎么做到生产和能过面试 | 建「为什么」的判断力 |
| `industry/` | 用什么做、各方案的取舍、业界谁在做 | **先读深潜原理卡，再读本层选型卡**，否则只会背产品名 |

## 7. 数据口径与刷新方法

- **项目元数据**（许可证、★、最后推送、是否归档）：截至 **2026-12-18**，来自 GitHub API（`gh api repos/<owner>/<repo>`）。
- **价格、冷启动、客户数**：均属会变动的商业信息，卡片中标注「厂商宣称 / 第三方实测（来源、日期）」，使用前请到官网复核。
- **刷新**：每季度跑一次 `gh api repos/<owner>/<repo> --jq '{license: .license.spdx_id, stars: .stargazers_count, pushed: .pushed_at, archived: .archived}'`，更新「状态」列与「坑与边界」中的并购/归档事件。
- **新增提醒**：MCP / A2A / OTel GenAI 等标准仍在演进，规范版本与日期以官方文档为准。

## 8. 进度看板

- [x] 01 沙箱与代码执行（2）
- [x] 02 Agent 编排框架（2）
- [x] 03 评测框架与基准（2）
- [x] 04 可观测与 Tracing（2）
- [x] 05 记忆层（2）
- [x] 06 RAG 检索与向量库（2）
- [x] 07 文档解析与网页采集（2）
- [x] 08 浏览器自动化与计算机使用（2）
- [x] 09 护栏与内容安全（2）
- [x] 10 模型网关与路由（2）
- [x] 11 推理服务与部署（2）
- [x] 12 微调与 Agentic RL 训练（2）
- [x] 13 MCP 与 Agent 互操作协议（2）
- [x] 14 工作流与 Agent 平台（2）
- [x] 15 Agent 身份、授权与连接器（2）
