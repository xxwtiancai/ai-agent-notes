# code · D6-安全与权限 实验代码

> 实验清单见 [../README.md](../README.md) 第 5 节。
> 代码约定见 [../../AGENTS.md](../../AGENTS.md) 第 5 节，本分支专属约束见 [../AGENTS.md](../AGENTS.md)。

## 约定

```python
"""
D6 / {子域编号} — 实验名
验证：这张卡想验证的那一个结论
跑法：python deep-dives/D6-安全与权限/code/{文件}.py
依赖：只允许 openai / anthropic / pydantic / httpx / rich 等基础库
"""
```

- 必须能独立跑，顶部写清"验证什么"
- 用 `assert` 或打印表格自测，不要只 print
- 密钥从环境变量读，绝不硬编码
- 单文件 ≤ 150 行，超了说明该拆
- **禁止 import agent 框架**（唯一例外：`code/framework-ref/`，且必须注明用途）

## 实验清单

- [ ] `01_threat_model.py` —— 威胁模型文档生成器（资产 / 攻击面 / 防线 / 残余风险）
- [ ] `02_injection_defense.py` —— 直接 + 间接注入的分层防御
- [ ] `03_indirect_injection.py` —— 构造"工具返回内容藏指令"的场景并防御
- [ ] `04_permission_model.py` —— 最小权限 + 工具授权 + 越权检测
- [ ] `05_hitl_gate.py` —— 审批流：高危操作拦截、暂存、恢复
- [ ] `06_audit_log.py` —— 审计日志 + 越权监控
- [ ] `07_redteam_dataset.py` —— 红队用例集 + 拦截率统计（**注意：payload 不入库**）
