# 训练选型-SFT-DPO-GRPO工具链

> **一句话结论**：先过**「该不该训」**（D11：评测 → 提示/RAG/上下文工程都试过 → 数据够）再选工具：**SFT** 单卡用 **Unsloth/LLaMA-Factory**，多卡用 **LLaMA-Factory/ms-swift/TRL**；**DPO** 用 **TRL**；**Agentic RL** 不动现有代码用 **Agent Lightning**，多步轻量用 **ART**，大规模集群用 **verl/OpenRLHF/SkyRL**；**奖励设计 + 防作弊 + 复现**比框架更决定成败。

- **深度**：★
- **所属**：industry / 12-微调与 Agentic RL 训练
- **依赖**：[[01-训练框架全景-微调与RL]]、[[01-微调vs提示工程vsRAG的决策判据]]
- **后续**：[[01-奖励设计的三种思路]]

---

## 0. 这个问题在问什么

「我们要不要微调？用什么工具？Agentic RL 上哪套？」—— 面试官要听：先有评测与数据判断，再谈框架；能说清 SFT/DPO/GRPO 的区别与工具对应；知道 RL 的风险（reward hacking、环境、成本）与替代方案（prompt/RAG/上下文工程）。

## 1. 核心框架

```
训练决策链（从右往左走，别上来就训）

  ① 评测发现问题：格式/领域知识/工具习惯/多步决策哪类？
  ② 更便宜的手段先试：prompt / 少样本 / RAG / 上下文管理 / 工作流约束 / 换模型
  ③ 仍不够 → 微调：SFT（学会任务格式/领域表达）→ DPO（偏好对齐）→ RL（多步决策优化）
  ④ 选工具（按目标 + GPU + 现有 Agent 栈）
  ⑤ 训练前定验收：同评测集前后对比、能力退化检查、复现条件、成本上限
```

**目标 → 工具映射**

| 目标 | 最省事 | 可控/可扩展 | 注意 |
|---|---|---|---|
| SFT（单卡/LoRA） | Unsloth、LLaMA-Factory（WebUI） | TRL + PEFT | 数据质量 > 数量；先小规模验证 |
| SFT（多卡/全参） | ms-swift、LLaMA-Factory | TRL + DeepSpeed/FSDP | 显存与吞吐、数据混合比例 |
| DPO/偏好优化 | TRL（DPO/ORPO 等） | LLaMA-Factory / ms-swift | 偏好对质量与长度偏差 |
| LLM RL（单机） | TRL（GRPO） | OpenRLHF | 奖励设计与稳定性 |
| LLM RL（大规模） | verl、OpenRLHF | verl（DAPO 等）、SkyRL、NeMo RL | 集群、rollout 推理（vLLM） |
| Agentic RL（不改 Agent） | Agent Lightning | 其自定义算法/奖励接口 | 适配库版本；奖励仍要设计 |
| Agentic RL（轻量多步） | ART | rLLM | 规模与算法广度有限 |
| Agentic RL（研究/大规模） | rLLM、AReaL、SkyRL | verl Agent、AgentRL | 需沙箱环境与稳定工具模拟 |

## 2. 最小模板

```python
def choose_train_stack(*, goal: str, gpus: int = 1, agent_stack: str = "custom",
                       need_cluster: bool = False) -> str:
    """
    goal: sft | dpo | rl_llm | rl_agent
    agent_stack: custom | langchain | openai-agents | autogen | other
    """
    if goal == "sft":
        if gpus <= 2 and not need_cluster:
            return "unsloth（LoRA/QLoRA 省显存）或 LLaMA-Factory（WebUI/多模型）"
        return "LLaMA-Factory / ms-swift（多卡、模型覆盖广）；要改训练循环用 TRL + PEFT"
    if goal == "dpo":
        return "TRL（DPO/ORPO 等，HF 原生）；不想写代码用 LLaMA-Factory / ms-swift"
    if goal == "rl_llm":
        if gpus >= 8 or need_cluster:
            return "verl 或 OpenRLHF（PPO/GRPO，大规模）"
        return "TRL GRPO（单机小规模）"
    if goal == "rl_agent":
        if agent_stack != "custom":
            return "agent-lightning（尽量不改现有 Agent 代码，支持主流框架）"
        if gpus >= 8 or need_cluster:
            return "verl（Agentic RL 规模训练）或 agent-lightning"
        return "art（轻量多步 GRPO）或 agent-lightning"
    return "先做评测与数据收集，再决定 SFT/RL"


assert choose_train_stack(goal="sft").startswith("unsloth")
assert choose_train_stack(goal="sft", gpus=8).startswith("LLaMA-Factory")
assert choose_train_stack(goal="dpo").startswith("TRL")
assert choose_train_stack(goal="rl_llm", gpus=2).startswith("TRL GRPO")
assert choose_train_stack(goal="rl_llm", gpus=8).startswith("verl")
assert choose_train_stack(goal="rl_agent", agent_stack="langchain").startswith("agent-lightning")
assert choose_train_stack(goal="rl_agent", agent_stack="custom", gpus=8).startswith("verl")
assert choose_train_stack(goal="rl_agent").startswith("art")
print("多步 Agent、LangChain 栈 →", choose_train_stack(goal="rl_agent", agent_stack="langchain"))
```

## 3. 变体与权衡

| 方案 | 组成 | 优点 | 代价 | 何时不用 |
|---|---|---|---|---|
| LoRA 微调 | Unsloth/LLaMA-Factory + 小数据 | 便宜、快、可多次迭代 | 能力上限受限、多卡扩展一般 | 需改变模型核心能力或大规模任务 |
| 全参 SFT | LLaMA-Factory/ms-swift/TRL+FSDP | 效果上限高、领域适配强 | GPU 成本高、易灾难性遗忘；要评测退化 | 单卡/数据不足 |
| DPO | TRL | 不需要奖励模型、比 PPO 简单 | 偏好对质量难保证、易长度偏置 | 没有可靠偏好数据 |
| GRPO/RL | TRL/verl/OpenRLHF | 对可验证任务（数学/代码/工具）提升明显 | 训练不稳定、需大量 rollout 算力、易刷奖励 | 无可靠奖励/不能沙箱 |
| Agentic RL | Agent Lightning/ART/verl | 让模型学会多步工具策略 | 环境与奖励工程重、收益不确定 | 单步/固定流程任务（用 SFT/工作流即可） |
| 不训练 | prompt/RAG/上下文/工作流改造 | 零训练成本、迭代快 | 上限受基座模型限制 | 领域格式稳定/数据积累到位 |

## 4. 坑与边界

- **没评测就训练**：无法证明微调有效，也无法发现能力退化；先建 D3 式任务集与 hold-out。
- **数据质量**：几十条干净样本常胜过几千条噪声；去重、防泄漏（评测集绝不能进训练）；合成数据会放大偏差。
- **奖励作弊**：RL 中模型会钻奖励空子（改测试、硬编码、跳过工具）；必须有独立评测与过程约束（回 D11）。
- **环境沙箱**：Agentic RL 的 rollout 会执行代码/工具，必须隔离、可复现、限流限时（回 01 沙箱）。
- **显存/成本**：rollout 与训练并行（verl/OpenRLHF）需大量 GPU；先小规模验证是否有收益，再放大。
- **许可**：框架 Apache/MIT 不覆盖模型权重与训练数据许可；商用前核对。
- **复现**：记录种子、数据版本、超参、镜像；否则无法解释涨跌。

## 5. 面试问答

**Q1：团队只有 2 张卡，想提升客服问答质量，怎么训？**
A：先确认评测问题（知识缺失→RAG；格式/语气/领域表达→SFT）。2 张卡用 Unsloth 或 LLaMA-Factory 做 LoRA SFT（几百到几千条高质量样本），同评测集前后对比；仍不够再考虑 DPO 偏好评。Agentic RL 不在这个规模考虑。
- 追问：LoRA 不够怎么办？→ 增加数据质量与覆盖、换更大基座模型、或上多卡全参；先看 error analysis 是哪类错误。

**Q2：什么时候值得做 Agentic RL？**
A：任务可验证（有成功判据）、多步决策可采样、有沙箱可大规模 rollout、且 SFT/工作流调优已经到瓶颈时。用 Agent Lightning 尽量复用现有 Agent 代码，先在小子集验证奖励与提升，再扩大。
- 追问：为什么不用 SFT 直接模仿成功轨迹？→ SFT 只能模仿、不能从失败中优化；RL 能优化多步决策，但需要奖励与稳定性；很多场景 SFT 已足够。

**Q3：怎么防 reward hacking？**
A：奖励由可验证结果 + 过程约束组成，保留独立 hold-out；监控「奖励涨但真实任务不涨」；做对抗性测试（不写具体绕过实现，只设计检查项）；将失败样本回灌奖励规则或环境约束。
- 追问：为什么不能只看训练奖励曲线？→ 奖励是代理指标，策略会钻空子；需要在独立测试集和线上行为上验证。

## 6. 关联卡片

- 原理：[[01-微调vs提示工程vsRAG的决策判据]]、[[05-先做评测再做训练]]、[[01-奖励设计的三种思路]]、[[02-reward-hacking的典型案例]]、[[04-训练效果的可复现性]]
- 同层：[[01-训练框架全景-微调与RL]]、[[02-推理部署选型-自建API与本地]]
- 落地：[[01-轨迹数据的收集方式]]

## 待补 TODO

- [ ] 补 LoRA vs 全参在 2 卡/8 卡下的成本与效果对比实验
- [ ] 补 Agent Lightning 最小可跑示例（改现有 Agent 不超过 20 行）
- [ ] 补 DPO 偏好数据长度偏置的检查脚本
