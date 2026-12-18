# 12-微调与 Agentic RL 训练

> **定位**：SFT / DPO / 偏好优化与 Agentic RL 的工具链：TRL、verl、Agent Lightning、OpenRLHF、LLaMA-Factory、ms-swift、Unsloth、NeMo RL、SkyRL、rLLM、ART、AReaL、AgentRL、PEFT。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-训练框架全景-微调与RL.md` ◆
- [x] `02-训练选型-SFT-DPO-GRPO工具链.md` ★

## 一句话结论

**先评测，再决定要不要训**（D11）：SFT/LoRA 省卡用 **Unsloth / LLaMA-Factory / ms-swift**，代码可控用 **TRL**；**Agentic RL** 若不想重写 Agent，就选 **Agent Lightning**（解耦 Agent 运行与训练）；大规模集群 RL 看 **verl / OpenRLHF / SkyRL / NeMo RL**；多步工具 Agent 的轻量 GRPO 看 **ART / rLLM / AReaL**。**奖励设计比框架重要**，先防 reward hacking。

## 本赛道要能回答的三问

1. 谁在做：Hugging Face（TRL、PEFT）、字节 Seed（verl）、Microsoft（Agent Lightning）、OpenRLHF 社区、LlamaFactory（hiyouga）、阿里 ModelScope（ms-swift）、Unsloth、NVIDIA（NeMo RL）、UC Berkeley Sky（SkyRL）、OpenPipe（ART）、蚂蚁/社区（AReaL）、清华（AgentRL）。
2. 各方案优势：Unsloth 的显存与速度、LLaMA-Factory/ms-swift 的开箱即用与模型覆盖、TRL 的 HF 原生与算法全、verl 的大规模 Agentic RL、Agent Lightning 的「不改 Agent 代码」、ART 的轻量多步 GRPO。
3. 怎么选：先判断是否该微调（prompt/RAG/评测优先）→ 目标（SFT/DPO/Agentic RL）→ 卡数 → 现有 Agent 栈（是否愿意改）→ 数据与奖励是否具备 → 迭代与复现。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 状态/许可证截至 2026-12-18

## 关联

- 原理卡：D11 [[01-微调vs提示工程vsRAG的决策判据]]、[[05-先做评测再做训练]]、[[01-Agent-Lightning的解耦设计]]、[[01-奖励设计的三种思路]]、[[02-reward-hacking的典型案例]]
