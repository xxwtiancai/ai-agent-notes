# code · D3-评测体系 实验代码

> 实验清单见 [../README.md](../README.md) 第 5 节。
> 代码约定见 [../../AGENTS.md](../../AGENTS.md) 第 5 节，本分支专属约束见 [../AGENTS.md](../AGENTS.md)。

## 约定

```python
"""
D3 / {子域编号} — 实验名
验证：这张卡想验证的那一个结论
跑法：python deep-dives/D3-评测体系/code/{文件}.py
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

- [x] `01_dataset.py` —— 20 条评测集（正常 12 + 边界 4 + 已知失败 4）〔机制模拟〕
- [x] `02_metrics.py` —— 三层指标的采集与汇总〔机制模拟〕
- [x] `03_graders.py` —— 一个代码评分器 + 一个 LLM-judge（含 rubric）〔机制模拟〕
- [x] `04_judge_calibration.py` —— 人工标注 10 条，对比 LLM-judge，量化偏差〔机制模拟〕
- [x] `05_error_analysis.py` —— 读轨迹 → 归类 → 输出失败簇分布〔机制模拟〕
- [x] `06_regression_gate.py` —— 回归门禁：对比基线，掉了就退出非零〔机制模拟〕
