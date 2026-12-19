# Workflow vs Agent：选型决策树

> **一句话结论**：先问「步骤能不能预先写死」—— 能写死就用 Workflow，写不死才用 Agent；大多数需求其实停在「增强型 LLM」就够了。

- **深度**：★
- **所属**：[[M01-认知与边界]]
- **依赖**：[[01-Agent是什么-定义光谱与四种用法]]
- **后续**：[[08-五种Workflow模式详解与最小实现]]

---

## 0. 这个问题在问什么

这是 2026 年 Agent 岗最高频的选型题（字节 / 百度 / 腾讯 / 得物都问过）。
工程上它决定三件事：**成本**（Agent 比 Workflow 贵一个量级）、**可控性**（Workflow 可审计，Agent 不可预测）、**评测难度**（Workflow 测每一步，Agent 只能测轨迹）。
答不好会直接暴露「只会用 Agent，不懂什么时候不该用」。

## 1. 核心框架

```
                     这个需求需要 LLM 吗？
                    ┌──────┴──────┐
                   否             是
                   │              │
              普通代码        一次调用 +（检索/示例）够吗？
                                  ┌────┴────┐
                                 够        不够
                                  │          │
                          增强型 LLM   步骤能预先枚举吗？
                       （大多数场景到此为止）  ┌────┴────┐
                                              能        不能
                                               │          │
                                          Workflow      Agent
                                      （+ 人工兜底）  （+ 预算/终止/评测）
```

**要点**：

1. **从最左端开始试**：能单次调用就别加循环；能用 Workflow 就别上 Agent。每往右移一格，成本和不确定性都涨。
2. **判据是「路径能否预先枚举」**，不是「任务难不难」。难但步骤固定的任务（如合同审查流水线）用 Workflow 更好；简单但路径不定的任务（如「帮我查一下这个报错怎么修」）反而要 Agent。
3. **真实项目是混合的**：外层 Workflow 管确定性步骤，内层用 Agent 做探索 —— 这也是面试里最容易加分的答案。

## 2. 最小模板

```python
# 选型决策器：把「路径能否枚举 / 容错度 / 成本预算」三个输入变成建议
def choose_architecture(needs_llm, single_call_enough, steps_enumerable,
                        fault_tolerant, budget_tight):
    if not needs_llm:
        return "普通代码"
    if single_call_enough:
        return "增强型 LLM"
    if steps_enumerable and not fault_tolerant:
        return "Workflow（确定性优先）"
    if steps_enumerable and fault_tolerant and budget_tight:
        return "Workflow（成本优先）"
    if not steps_enumerable:
        return "Agent（需配套：预算护栏 + 终止条件 + 评测集）"
    return "Workflow + 局部 Agent（混合）"

# 自测：三个真实需求
cases = [
    ("把工单按类型分派给对应队列", dict(needs_llm=True, single_call_enough=True,
                                      steps_enumerable=True, fault_tolerant=True, budget_tight=True)),
    ("根据报错日志定位并修复 bug", dict(needs_llm=True, single_call_enough=False,
                                    steps_enumerable=False, fault_tolerant=True, budget_tight=False)),
    ("生成周报：取数 → 汇总 → 排版", dict(needs_llm=True, single_call_enough=False,
                                    steps_enumerable=True, fault_tolerant=False, budget_tight=True)),
]
for task, kw in cases:
    print(f"{task} → {choose_architecture(**kw)}")
assert choose_architecture(**cases[0][1]) == "增强型 LLM"
print("自测通过")
```

## 3. 变体与权衡

| 选型 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 增强型 LLM | 单轮问答、分类抽取、单次检索 | 最低 | 需要多步且步间有依赖 |
| Workflow | 步骤清晰、要可审计、容错低 | 要写编排代码；改需求要改代码 | 步骤无法预先枚举 |
| Agent | 路径不确定、要探索、能容错 | token 多、延迟高、难测、可能死循环 | 能用 Workflow 解决、对延迟/成本敏感 |
| 混合（Workflow 嵌 Agent） | 主体流程确定、个别环节要探索 | 架构复杂度 | 团队还没有可观测能力（先别混） |

**选择判据**：**问三个问题** —— ① 路径能枚举吗？② 错一次的代价大吗？③ 预算和延迟卡得紧吗？三问下来至少有一个「Workflow 更合适」，就别上 Agent。

## 4. 坑与边界

- ⚠️ **「这个任务很难，所以用 Agent」** —— 难不难不是判据，路径能不能枚举才是。
- ⚠️ **为了简历好看硬上 Agent** —— 面试官一问「为什么不用 Workflow」就露馅。
- ⚠️ **把 Workflow 当成「低端方案」** —— 生产里大多数稳定系统是 Workflow，这是成熟选择不是妥协。
- ⚠️ **混合架构没做边界划分** —— 外层 Workflow 和内层 Agent 的职责没分清，最后既不可控也不灵活。
- ⚠️ **忽略「增强型 LLM」** —— 很多时候一次调用 + 检索就够了，加循环纯属浪费。

## 5. 面试问答

**Q1：Agent 和 Workflow 什么关系？分别适合什么场景？判断依据是什么？（字节 / 百度 / 腾讯广告 / 得物）**

**A**：不是对立，是控制权的光谱两端。Workflow 的步骤由代码写死，Agent 的步骤由模型按中间结果动态决定。判断依据是**路径能不能预先枚举**：能枚举且容错低 → Workflow（可控、可审计、成本低）；不能枚举、需要探索和重试 → Agent（贵、难测、但灵活）。我一般还会看两点：错一次的代价（代价高就 Workflow + 人工兜底）和预算（预算紧就 Workflow）。实际项目里常见混合：外层 Workflow 管确定性步骤，内层用 Agent 做探索。

> **追问 1**：那是不是 Agent 一定比 Workflow 强？
> **答**：不是。Agent 的代价是 token 多（据 ReAct 论文，循环型 Agent 的 token 开销约为单轮直答的数倍）、延迟高、不可预测、难评测。能用 Workflow 稳定解决的场景，上 Agent 是负优化。
>
> **追问 2**：怎么算「步骤能预先枚举」？
> **答**：看分支是否由中间结果决定。比如「取数→汇总→排版」分支固定，能枚举；「看日志→猜原因→查代码→验证」每一步取决于上一步看到什么，不能枚举。

**Q2：搭一个大模型应用，如何在「单次提示词 / Workflow / Agent」三种方案之间选型？**

**A**：按顺序试，从左到右。先试单次提示词 +（检索/示例）—— 能解决就别加东西；不够再试 Workflow —— 把步骤写死，加错误处理；还不行的（路径确实无法预先枚举、且能接受不确定性和成本）才上 Agent。一个实用的经验法则：**先问「我能不能把流程画成一张确定的流程图」**，能画出来就是 Workflow。

> **追问**：如果需求方坚持要 Agent 呢？
> **答**：先问清楚他要的是什么 —— 多半是「要灵活」或「要少写代码」。可以给折中：Workflow 主体 + 一个 Agent 环节；或者先做 Workflow 跑通，再逐步放开某个环节给模型决策。同时把 Agent 的代价讲清楚（成本、延迟、评测复杂度）。

## 6. 关联卡片

- [[01-Agent是什么-定义光谱与四种用法]]
- [[08-五种Workflow模式详解与最小实现]]
- [[07-失败模式总览-幻觉context-rot工具幻觉JSON崩坏死循环]]
- [[06-死循环检测与三层防护]]
- 深潜层：[[D3-评测体系]]（选型对不对，用数据说话）
- 深潜层：[[D10-垂直Agent深潜]]（垂直场景里「何时该用 Workflow」）

## 待补 TODO

- [x] 说明：真实项目复盘需个人素材，本仓库不虚构案例；可套 `projects/` 模板自行补写
- [ ] 核实 ReAct 论文里 token 开销倍数的准确表述与出处
- [ ] 补「混合架构」的边界划分示例（哪类环节适合内嵌 Agent）
