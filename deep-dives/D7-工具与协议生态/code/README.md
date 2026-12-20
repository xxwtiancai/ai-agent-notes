# code · D7-工具与协议生态 实验代码

> 实验清单见 [../README.md](../README.md) 第 5 节。
> 代码约定见 [../../AGENTS.md](../../AGENTS.md) 第 5 节，本分支专属约束见 [../AGENTS.md](../AGENTS.md)。

## 约定

```python
"""
D7 / {子域编号} — 实验名
验证：这张卡想验证的那一个结论
跑法：python deep-dives/D7-工具与协议生态/code/{文件}.py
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

- [x] `01_function_calling.py` —— FC 底层机制演示 + 参数格式错误的工程处理〔机制模拟〕
- [x] `02_tool_aci.py` —— 好工具 vs 坏工具的对照（命名 / 参数 / 错误 / 输出）〔机制模拟〕
- [x] `03_mcp_server.py` —— 真实 MCP Server（2 tool + 1 resource + 1 prompt）〔真实子进程 stdio〕
- [x] `04_mcp_client.py` —— MCP Client 实现〔真实子进程 stdio〕
- [x] `05_skills_progressive.py` —— 渐进式披露实现 + token 节省量化〔机制模拟〕
- [x] `06_tool_governance.py` —— 100 个工具的检索 / 分层 / 消歧〔机制模拟〕
- [x] `07_robustness.py` —— 校验 / 重试 / 超时 / 幂等 / 熔断 / 异常隔离〔机制模拟〕
- [x] `08_a2a_demo.py` —— Agent Card + JSON-RPC 最小交互〔机制模拟〕
