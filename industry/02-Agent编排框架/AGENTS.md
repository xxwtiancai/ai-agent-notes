# 02-Agent 编排框架 · 子域 AGENTS

> 遵循 `../AGENTS.md`；下面是本赛道**专有**约束。

## 硬约束

1. **分清四类东西**：代码库（LangGraph、Pydantic AI、CrewAI…）、托管平台（LangGraph Platform、Vertex AI Agent Engine、Mastra Cloud）、成品 Agent 应用（OpenHands、Claude Code）、SDK 背后的付费模型 API。不要把「框架 MIT 开源」写成「整套平台开源」。
2. **状态与归属必须准确**：
   - AutoGen 仓库 2026-11 已归档，后续归入 `microsoft/agent-framework`（合并 Semantic Kernel 与 AutoGen 的路线）；
   - OpenAI Swarm 是教学项目，已归档，生产用 OpenAI Agents SDK；
   - Mastra 是 open-core（`ee/` 目录商业）；LangGraph Platform 为商业产品；Claude Agent SDK 开源但模型是商业 API。
3. **不把「支持多 Agent」当卖点**：必须写清代价（token 放大、错误传播、调试难度），并回链 D8 的「何时不该用多智能体」。
4. **语言生态要写**：Python 为主 / TypeScript / Java（ADK-Java）/ 多语言；不要只写「支持多种语言」。
5. **决策函数**：必须覆盖「不需要框架」这个输出（手写 Loop），以及至少 4 个生态选项（OpenAI / Anthropic / Google / AWS / Microsoft / neutral）。
6. **不做排名**：只写「适合什么约束」，不写「最好用」。
