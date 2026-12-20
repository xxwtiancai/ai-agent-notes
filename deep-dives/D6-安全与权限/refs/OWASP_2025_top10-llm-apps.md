# OWASP_2025_top10-llm-apps

> 类型：社区标准 / 风险分类框架
> 一手出处：OWASP Top 10 for Large Language Model Applications（genai.owasp.org，2025 版；版本与条目以官网为准）
> 对应卡片：[[02-五类高发风险]]]]、[[03-六类威胁机制表]]]]、[[01-直接注入的形态与防线]]]]、[[01-最小权限的设计]]]]；分级：P0
> 精读日期：2026-12-19

## 一句话结论
OWASP LLM Top 10 是一套**风险分类清单**（不是防护方案）：它的价值在于给威胁建模提供不遗漏的 checklist，但每条风险的防线仍要自己落到机制层。

## 核心机制（风险类别大意，按其历届条目归纳）
- **提示注入**（LLM01）：直接与间接注入，模型无法可靠区分数据与指令 → 防线在权限/能力白名单，不在提示词。
- **敏感信息泄露**（LLM02）：输出夹带训练数据/上下文中的敏感信息 → 出站过滤 + 脱敏 + 最小上下文。
- **供应链**（LLM03）：第三方模型、插件、MCP Server、依赖包的完整性 → 来源校验、权限最小化、版本锁定。
- **数据与模型投毒**（LLM04）：训练/检索数据被污染 → 数据源治理 + 记忆写入判据 + 防污染检索。
- **不当输出处理**（LLM05）：下游把模型输出当可信输入直接执行/渲染 → 编码转义、参数化、二次校验。
- **过度代理权（Excessive Agency）**（LLM06）：给 Agent 过多权限/工具/自主性 → 最小权限、审批、限额、人工介入。
- **系统提示泄露**（LLM07）：不代表能保护系统，不能把密钥/规则靠"藏在提示里"。
- **向量与嵌入弱点**（LLM08）：向量库越权检索、跨租户串数据 → 作用域隔离、访问控制。
- **错误信息/幻觉**（LLM09）：不实输出被信任 → 引用校验、可验证断言、人工复核。
- **无界消耗**（LLM10）：token/工具调用被拖着无限消耗 → 预算护栏、步数上限、熔断。
- 2025 版编号已核对：LLM01 Prompt Injection · LLM02 Sensitive Information Disclosure · LLM03 Supply Chain · LLM04 Data and Model Poisoning · LLM05 Improper Output Handling · LLM06 Excessive Agency · LLM07 System Prompt Leakage · LLM08 Vector and Embedding Weaknesses · LLM09 Misinformation · LLM10 Unbounded Consumption（来源：genai.owasp.org 2025）。

## 数据与实验
- 分类框架文档，不含实验数据；条款解释与案例以官网为准。

## 可迁移到工程的结论
- 渗透测试/红队用例设计时按 Top 10 逐条核对可观测性与拦截率（`code/07_redteam_dataset.py` 的 5 类用例可扩成 10 类）。
- "Excessive Agency" 与本仓最小权限、审批门直接对应（`04_permission_model.py`、`05_hitl_gate.py`）。
- "无界消耗"必须有独立预算护栏与熔断（见 D9·05、D7·07）。

## 局限与反驳
- 分类清单面向 LLM 应用整体，对 Agent 多步交互/多 Agent 协作的边界覆盖弱（本仓 D8 隔离、D6·04 连续认证补足）。
- 条目偏"风险命名"，不给出各风险的量化发生率；不能拿来当"已防护"的证明。
