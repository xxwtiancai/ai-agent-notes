# code · D11-AgenticRL与训练 实验代码

> 实验清单见 [../README.md](../README.md) 第 5 节。
> 代码约定见 [../../AGENTS.md](../../AGENTS.md) 第 5 节，本分支专属约束见 [../AGENTS.md](../AGENTS.md)。

## 约定

```python
"""
D11 / {子域编号} — 实验名
验证：这张卡想验证的那一个结论
跑法：python deep-dives/D11-AgenticRL与训练/code/{文件}.py
依赖：只允许 openai / anthropic / pydantic / httpx / rich 等基础库
"""
```

- 必须能独立跑，顶部写清"验证什么"
- 用 `assert` 或打印表格自测，不要只 print
- 密钥从环境变量读，绝不硬编码
- 单文件 ≤ 150 行，超了说明该拆
- **禁止 import agent 框架**（唯一例外：`code/framework-ref/`，且必须注明用途）

## 实验清单

**实验性质**：除标注「真实子进程」者外，其余实验均为**确定性机制模拟**（纯标准库、不调用真实模型 API；文中数字为示例/估算，不是线上实测基准）。

- [x] `01_finetune_decision.py` —— 微调 / 提示工程 / RAG 的决策检查表（可执行的判据）〔机制模拟〕
- [x] `02_trajectory_collect.py` —— 轨迹收集与清洗〔机制模拟〕
- [x] `03_sft_minimal.py` —— 最小 SFT 流程（轨迹 → 数据集 → 训练）〔机制模拟〕
- [x] `04_reward_design.py` —— 奖励函数设计 + reward hacking 演示〔机制模拟〕
- [x] `05_eval_before_after.py` —— 训练前后评测对比 + 退化检测〔机制模拟〕
- [x] `06_grpo_minimal.py` —— GRPO 最小实现（算力允许时）〔机制模拟〕
