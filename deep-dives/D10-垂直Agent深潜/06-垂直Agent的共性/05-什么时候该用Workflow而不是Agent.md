# 什么时候该用Workflow而不是Agent

> **一句话结论**：**流程确定、可枚举、合规要求高 → Workflow**；**需要判断、输入开放、要适应变化 → Agent**；**判断表**的核心是四个维度：**确定性 / 输入开放性 / 对合规审计的要求 / 失败代价**；**多数真实系统是「Workflow 骨架 + 局部 Agent」**。

- **深度**：★★★
- **所属**：[[D10-垂直Agent深潜]] / 06-垂直Agent的共性
- **依赖**：[[04-垂直Agent该固化的部分]]
- **后续**：[[06-垂直Agent的成本与收益]]

---

## 0. 这个问题在问什么

「这件事到底要不要 Agent？」—— 施工图提醒：**与 M01 重复**是常见错误；本卡只做**判断表 + 决策树**，概念定义见 M01。

## 1. 核心框架

```
判断四维

  ① 确定性     步骤是否固定可枚举
  ② 输入开放   输入是否多样化 / 无法预先列出
  ③ 合规审计   是否要求可审计的固定路径
  ④ 失败代价   错一次的代价（钱 / 事故）

  规则：
    确定性高 + 输入封闭 → Workflow
    确定性低 + 输入开放 → Agent
    其余 → 混合（Workflow 骨架 + 局部 Agent 判断）
```

**判断表**

| 维度 | 用 Workflow | 用 Agent | 理由 |
|---|---|---|---|
| 确定性 | 步骤固定、可枚举 | 步骤依赖现场判断 | 固定路径可测可审计 |
| 输入开放 | 输入形态有限 | 输入多样 / 随意 | 开放输入需理解 |
| 合规审计 | 必须可审计路径 | 允许路径由模型决定 | 审计要可复现 |
| 失败代价 | 低 / 可重放 | 高但需要适应 | 高代价要控路径 |
| 变化频率 | 流程稳定 | 需求常变 | Workflow 改起来贵 |

## 2. 最小模板

```python
def choose_paradigm(fixed_steps: bool, open_input: bool,
                    strict_audit: bool, high_risk: bool) -> str:
    if fixed_steps and not open_input:
        return "workflow"
    if strict_audit and fixed_steps:
        return "workflow"
    if fixed_steps and open_input:
        return "workflow_with_agent_step"
    if open_input and not strict_audit:
        return "agent"
    if high_risk and not fixed_steps:
        return "agent_with_approval"
    return "hybrid"

assert choose_paradigm(True, False, False, False) == "workflow"
assert choose_paradigm(False, True, False, False) == "agent"
assert choose_paradigm(True, False, True, True) == "workflow"
assert choose_paradigm(True, True, False, False) == "workflow_with_agent_step"
assert choose_paradigm(False, False, True, True) == "agent_with_approval"
print(choose_paradigm(False, True, False, True))
```

## 3. 变体与权衡

| 形态 | 可靠 | 灵活 | 何时用 |
|---|---|---|---|
| 纯 Workflow | 高 | 低 | 稳定流程 |
| 纯 Agent | 低 | 高 | 开放任务 |
| Workflow + Agent 步骤 | 中高 | 中 | 推荐 |
| Agent + 审批 | 中 | 中高 | 高风险开放任务 |

**选择判据**：**「你能把流程画出来吗？输入能列完吗？」** —— 都能 → Workflow；有一个不能 → 混合或 Agent。

## 4. 坑与边界

- ⚠️ **与 M01 重复** —— 施工图提醒；概念定义与框架选型见 M01，本卡只做判断表。
- ⚠️ **什么都上 Agent** —— 简单流程用 Agent 又贵又不可测。
- ⚠️ **什么都写死** —— 开放输入下 Workflow 天天破。
- ⚠️ **把「混合」当无脑折中** —— 混合也要设计边界（哪些步骤固定、哪些给模型）。
- **边界**：概念 / 选型方法论见 M01；编排实现见 D2。

## 5. 面试问答

**Q：什么时候该用 Workflow，什么时候用 Agent？**

**A**：四维判断：确定性（步骤固定可枚举 → Workflow）、输入开放度（多样随意 → Agent）、合规审计要求（要可复现的固定路径 → Workflow）、失败代价（高代价要控路径）。规则是：确定性高 + 输入封闭用 Workflow；确定性低 + 输入开放用 Agent；其余混合 —— 「Workflow 骨架 + 局部 Agent 判断」是多数真实系统的选择，因为既要可靠也要处理变化。概念定义在 M01 讲，这里只给判断。

> **追问**：混合怎么设计边界？
> **A**：先画流程，把「顺序固定、有硬规则、要审计」的步骤固定下来（状态机 / 规则引擎），把「需要理解输入、有歧义、要解释」的步骤留成 Agent 步骤（受限工具集），并在交界处放校验。

## 6. 关联卡片

- [[04-垂直Agent该固化的部分]]
- [[03-固定工作流vs动态判断]]
- [[06-垂直Agent的成本与收益]]

## 待补 TODO

- [ ] 补 M01 对应卡片的指针（对齐概念）
- [ ] 补「混合边界」的设计示例
