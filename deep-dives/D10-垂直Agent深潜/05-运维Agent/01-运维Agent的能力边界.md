# 运维Agent的能力边界

> **一句话结论**：运维 Agent 按**能力分级**：**只读诊断 → 给建议 → 低危执行 → 高危执行** —— 每一级有**准入条件**（权限 / 审批 / 环境）；**高危执行默认不开放**；能力边界要**写进工具权限**而不是提示词。

- **深度**：★★★
- **所属**：[[D10-垂直Agent深潜]] / 05-运维Agent
- **依赖**：[[07-τ-bench类评测的启发]]
- **后续**：[[02-高危操作的审批与回滚]]、[[04-只读操作与写操作的分离]]

---

## 0. 这个问题在问什么

「运维 Agent 能干什么、不能干什么？」—— 施工图提醒：**边界模糊**是常见错误。

## 1. 核心框架

```
四级能力 阶梯（从安全到危险）

  L1 只读诊断   查日志 / 指标 / 配置 / 状态      ← 默认开放
  L2 给建议     出方案 / 改法，不执行            ← 默认开放
  L3 低危执行   重启单实例 / 改非生产配置 / 扩缩容  ← 审批 / 白名单
  L4 高危执行   改生产 / 删数据 / 全局变更        ← 默认关闭，严格审批

  每级准入：环境（test/staging/prod）× 操作类型 × 审批 × 时间窗
  ⚠️ 不做什么要明确写（比如「不直接改数据库」）
```

**能力分级表**

| 级 | 能做什么 | 准入条件 | 工具 |
|---|---|---|---|
| L1 | 读日志、指标、配置、状态 | 默认 | 只读工具 |
| L2 | 方案、脚本草稿、影响面分析 | 默认 | 无执行权限 |
| L3 | 单实例重启、扩缩容、灰度 | 审批 / 白名单 / 窗口 | 低危写工具 |
| L4 | 生产变更、删库、全量重启 | 双人审批 + 回滚 + 窗口 | 高危写工具 |

## 2. 最小模板

```python
CAPS = {
    "read_logs": "L1", "get_metrics": "L1", "restart_instance": "L3",
    "scale_pool": "L3", "delete_data": "L4", "change_prod_config": "L4",
}

def allowed(tool: str, env: str, approver: str | None = None,
            window_ok: bool = True) -> str:
    lvl = CAPS.get(tool)
    if lvl is None:
        return "deny_unknown"
    if lvl in ("L1", "L2"):
        return "allow"
    if env == "prod" and not window_ok:
        return "deny_outside_window"
    if lvl == "L3":
        return "allow" if approver else "need_approval"
    return "allow" if approver == "two_person" else "need_two_person_approval"

assert allowed("read_logs", "prod") == "allow"
assert allowed("restart_instance", "staging", approver="oncall") == "allow"
assert allowed("restart_instance", "prod") == "need_approval"
assert allowed("delete_data", "prod", approver="one") == "need_two_person_approval"
assert allowed("change_prod_config", "prod", approver="two_person", window_ok=False) == "deny_outside_window"
print(allowed("scale_pool", "prod", approver="oncall"))
```

## 3. 变体与权衡

| 方案 | 安全 | 效率 | 何时用 |
|---|---|---|---|
| 全只读 | 最高 | 低 | 初期 / 生产 |
| 分级开放（本卡） | 高 | 高 | 推荐 |
| 全开放 | 最低 | 最高 | 不要 |
| 仅测试环境执行 | 中 | 中 | 试验期 |

**选择判据**：**「这个操作在生产执行错了会怎样？」** —— 会出事故就归 L4；改完能立刻回滚的归 L3。

## 4. 坑与边界

- ⚠️ **边界模糊** —— 施工图常见错误；要分级 + 每级准入条件。
- ⚠️ **把边界写进提示词** —— 模型被说服就越级；必须在工具权限。
- ⚠️ **L3 动不动就放行生产** —— 生产要窗口 + 审批。
- ⚠️ **没有「不做什么」清单** —— 没说不能做数据库直改。
- **边界**：权限模型归 D6 · 03；本卡讲**运维场景的能力分级**。

## 5. 面试问答

**Q：运维 Agent 的能力边界怎么划？**

**A**：分四级：L1 只读诊断（日志/指标/配置/状态）默认开放；L2 给建议不执行；L3 低危执行（重启单实例、扩缩容、灰度）要审批/白名单/维护窗口；L4 高危执行（生产变更、删数据、全局重启）默认关闭，要双人审批 + 回滚 + 窗口。准入还看环境（test/staging/prod）。同时要明确「不做什么」。关键：边界必须落在工具权限上，不是提示词里。

> **追问**：为什么 L2「给建议」也算一级？
> **A**：因为建议本身也有风险（会被人照做）；但它的收益远大于风险，所以默认开放，但要在输出里标「未执行 / 需人工确认」。

## 6. 关联卡片

- [[02-高危操作的审批与回滚]]
- [[04-只读操作与写操作的分离]]
- [[06-为什么运维Agent风险最高]]

## 待补 TODO

- [ ] 补「不做什么」清单模板
- [ ] 补 L3/L4 的操作类型枚举
