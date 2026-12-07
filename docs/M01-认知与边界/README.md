# M01 · 认知与边界（Day 1 上午）

> **模块一句话**：Agent 不是"更聪明的 ChatGPT"，而是**把 LLM 放进一个能观察、能行动、能根据结果再决策的循环里**。
> 一切工程复杂度，都来自"模型输出是不确定的，而业务要求是确定的"这一对矛盾。

- **深度**：★ 必懂内核
- **前置**：无（这是起点）
- **后续**：[[M02-Agent-Loop与经典范式]]

---

## 模块目标

学完这一模块，你应该能：

1. 说清 Agent / Chatbot / Workflow / RPA 四者的边界，并给出选型判据。
2. 用一句话向非技术面试官解释 Agent。
3. 复述 Anthropic 的五种 workflow 模式，并判断一个需求该用哪种。
4. 说出 Agent 的典型失败模式，并知道每种失败该去哪一层找原因。
5. 掌握够用的 LLM 底座知识（token、上下文、采样、结构化输出、推理模型）。

## 核心框架

```
Agent = LLM（大脑）
      + 规划 Planning（拆解目标）
      + 记忆 Memory（跨轮次保持状态）
      + 工具 Tools（改变外部世界）
      + 反馈循环 Feedback Loop（根据观察再决策）
```

**最关键的一个区分**（Anthropic《Building effective agents》）：

| | Workflow | Agent |
|---|---|---|
| 控制流由谁决定 | 预设代码路径 | 模型自己决定 |
| 确定性 | 高 | 低 |
| 灵活性 | 低 | 高 |
| 成本 / 延迟 | 低 | 高 |
| 适用 | 步骤清晰、容错低 | 路径不确定、需要探索 |

**选型决策树**：

```
需要 LLM 吗？
├─ 不需要 → 普通代码
└─ 需要
   ├─ 单次调用 + 检索/示例 就够？ → 增强型 LLM（augmented LLM）★ 大多数场景到此为止
   └─ 不够
      ├─ 步骤可预先枚举？ → Workflow（prompt chaining / routing / parallel / orchestrator-workers / evaluator-optimizer）
      └─ 步骤取决于中间结果？ → Agent
```

## 子卡片清单

- [ ] `01-Agent是什么-定义光谱与四种用法.md` ★
- [ ] `02-Workflow-vs-Agent-选型决策树.md` ★
- [ ] `03-Agent公式拆解-五个组件各自解决什么.md` ★
- [ ] `04-范式演进史-从符号主义到LLM-Agent.md` ○
- [ ] `05-LLM底座够用就好-token上下文采样结构化输出.md` ★
- [ ] `06-推理模型与CoT-什么时候需要慢思考.md` ◆
- [ ] `07-失败模式总览-幻觉context-rot工具幻觉JSON崩坏死循环.md` ★
- [ ] `08-五种Workflow模式详解与最小实现.md` ◆
- [ ] `09-多模态与模型路由入门.md` ○

## 必答问题（面试题种子）

1. 用大白话说清什么是 Agent，让非技术面试官也能听懂。（字节）
2. Agent 和 Workflow 什么关系？分别适合什么场景？判断依据？（字节 / 百度 / 腾讯 / 得物）
3. 为什么要用 Agent 而不是直接调大模型？Agent 有哪些弊端？（字节 / 快手 / 腾讯）
4. Agent 与 Siri 等传统智能助手的核心差异？（字节）
5. 搭一个大模型应用，如何在「单次提示词 / Workflow / Agent」三种方案间选型？
6. 什么时候该固化成垂直领域 Agent，什么时候要保系统泛化性？
7. 企业落地 Agent 最大的瓶颈是什么？
8. 常见 Agent 架构模式有哪些？（阿里）
9. Agent 如何选择底层大模型？多 Agent 场景下主/子 Agent 该用一样大的模型吗？（阿里 / 滴滴）
10. 你怎么判断"这个需求不该用 Agent"？

## 验收标准

- [ ] 不看笔记，画出 Agent 五组件图并解释每个组件解决什么问题。
- [ ] 给出 3 个真实需求，判断各自该用单次调用 / Workflow / Agent，并说明理由。
- [ ] 列出 6 种典型失败模式，并说明每种的第一排查位置。
- [ ] 用 15 秒向别人讲清 Agent 与 Chatbot 的区别。

## 必读一手资料

1. **Anthropic《Building effective agents》**（最高优先级，半天读完，反复读）
2. **OpenAI《A Practical Guide to Building Agents》**
3. Anthropic《Effective context engineering for AI agents》（先扫，读 M04 时精读）
4. Microsoft《AI Agents for Beginners》第 1–4 课

## 常见坑

- ⚠️ **一上来就学框架**：没手写过 Loop，框架永远是黑盒（→ M02 专门解决）。
- ⚠️ **把"接了工具的 ChatGPT"叫 Agent**：没有循环、没有自主决策，就不是 Agent。
- ⚠️ **为了用 Agent 而用 Agent**：能写函数解决的任务别用 Agent。

## 待补 TODO

- [ ] 整理 2026 年主流模型的能力/价格/上下文窗口对照表
- [ ] 补充"Agent 能力边界"的量化数据（如 METR 长任务时间地平线）
