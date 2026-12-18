# 12-微调与 Agentic RL 训练 · 子域 AGENTS

> 遵循 `../AGENTS.md`；下面是本赛道**专有**约束。

## 硬约束

1. **区分「微调工具」与「Agentic RL 框架」**：LLaMA-Factory/ms-swift/Unsloth/PEFT 偏微调与偏好优化；verl/OpenRLHF/SkyRL/NeMo RL 偏 RL 训练；Agent Lightning/ART/rLLM/AReaL 面向 Agent 多步轨迹。不要混成一张「训练框架」表。
2. **许可证**：主流均为 Apache-2.0 或 MIT；但模型权重许可、训练数据许可是另一层（合成数据/ crawled 数据来源要合法）。
3. **必须写「先评测再做训练」**：任何训练建议都要有「训练前后同评测集对比 + 能力退化检查 + 复现实验条件」；不得暗示「微调能解决一切」。
4. **数字标注**：加速比/显存节省/吞吐属具体硬件与配置（GPU 型号、LoRA rank、序列长度、batch），标「官方宣称/实测（配置、日期）」，不得裸写数字。
5. **奖励与作弊**：写清 reward hacking 的类型与检测（回链 D11）；禁止设计/描述规避评测作弊的具体实现；用占位符。
6. **复现要求**：写清随机种子、数据版本、环境镜像与日志；D11 有对应复现卡。
7. **代码**：决策函数覆盖「SFT / DPO / Agentic RL（自定义栈/第三方栈） / LLM RL / 云 API」等输出。
