# code · D8-多智能体系统 实验代码

> 实验清单见 [../README.md](../README.md) 第 5 节。
> 代码约定见 [../../AGENTS.md](../../AGENTS.md) 第 5 节，本分支专属约束见 [../AGENTS.md](../AGENTS.md)。

## 约定

```python
"""
D8 / {子域编号} — 实验名
验证：这张卡想验证的那一个结论
跑法：python deep-dives/D8-多智能体系统/code/{文件}.py
依赖：只允许 openai / anthropic / pydantic / httpx / rich 等基础库
"""
```

- 必须能独立跑，顶部写清"验证什么"
- 用 `assert` 或打印表格自测，不要只 print
- 密钥从环境变量读，绝不硬编码
- 单文件 ≤ 150 行，超了说明该拆
- **禁止 import agent 框架**（唯一例外：`code/framework-ref/`，且必须注明用途）

## 实验清单

- [x] `01_patterns.py` —— 五种协作模式各实现一个最小版
- [x] `02_decompose_dispatch.py` —— 任务分解 + 动态分派 + 失败回退
- [x] `03_communication.py` —— JSON 消息异步通信 + 结果回收 + 通信失败兜底
- [x] `04_isolation.py` —— 上下文 / 权限 / 存储三层隔离
- [x] `05_conflict.py` —— 结论不一致的处理（投票 / 仲裁 / 辩论）
- [x] `06_benefit_eval.py` —— **单 Agent vs 多 Agent 的对照实验**（含成本与成功率）
