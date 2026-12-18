# 设计一套Skill系统-完整方案

> **一句话结论**：一套 Skill 系统要覆盖**六个环节**：**存储 → 索引 → 披露 → 权限 → 评测 → 演进** —— 存储放正文与附件、索引放元数据、披露按四层加载、权限按最小工具集、评测看触发与效果、演进有版本与退役机制；面试按这六段讲就完整。

- **深度**：★★★
- **所属**：[[D7-工具与协议生态]] / 04-Skills系统设计
- **依赖**：[[07-Skill与Subagent的边界]]
- **后续**：[[09-Skill的权限与安全]]、[[10-Skill的评测]]

---

## 0. 这个问题在问什么

「如果让你设计一套 Skill 系统，你怎么做？」—— 开放设计题；要**端到端覆盖六环节**，不是只讲加载。

## 1. 核心框架

```
架构（六环节）

  存储    skills/<name>/SKILL.md + references/ + scripts/   版本化、可评审
  索引    name + desc + tags + group + owner 的元数据表    常驻/检索用
  披露    四层：name → desc → body → references（见 02 卡）
  权限    allowed-tools / requires-sandbox / owner         与 D6 授权模型对齐
  评测    触发准确率 / 加载效率 / 任务效果提升（见 10 卡）
  演进    版本号 / 废弃 / 灰度 / 变更需评审 + 回归
```

**关键设计决策与权衡**

| 环节 | 决策点 | 选项 | 推荐 |
|---|---|---|---|
| 存储 | 单文件 vs 目录包 | 目录包（可带附件） | 目录包 |
| 索引 | 全量常驻 vs 检索 | 按数量决定（见 05 卡） | <50 全量，以上分层/检索 |
| 披露 | 是否允许附件 | 允许但正文须写「何时读」 | 允许 |
| 权限 | 工具集写在哪 | skill 声明 + 平台校验 | 声明 + 最小集 |
| 评测 | 只看触发率? | 触发 + 加载 + 效果 | 三者都看 |
| 演进 | 谁可改 | owner + 评审 | owner + 评审 + 回归 |

## 2. 最小模板

```python
# 六环节的最小数据模型（示意，不含存储实现）
def make_skill_spec(name: str, desc: str, body: str,
                    tools: list[str], owner: str, version: str) -> dict:
    assert name and desc and body and owner and version
    return {
        "storage":   {"path": f"skills/{name}/SKILL.md", "attachments": []},
        "index":     {"name": name, "desc": desc, "tags": [], "group": "default", "owner": owner},
        "disclosure": {"layer0": name, "layer1": desc, "layer2": body, "layer3": "on_demand"},
        "permission": {"allowed_tools": tools, "requires_sandbox": False},
        "eval":      {"trigger_acc": None, "load_eff": None, "effect_gain": None},
        "evolution": {"version": version, "status": "active"},
    }

spec = make_skill_spec("refund-review", "退款审核流程；不用于查单",
                       "steps: 查单 → 核金额 → 超限审批",
                       ["search_orders", "refund"], "客服组", "1.0.0")
assert all(k in spec for k in ("storage", "index", "disclosure", "permission", "eval", "evolution"))
assert set(spec["permission"]["allowed_tools"]) == {"search_orders", "refund"}
print(spec["disclosure"]["layer1"])
```

## 3. 变体与权衡

| 规模 | 存储 | 索引 | 披露 | 何时用 |
|---|---|---|---|---|
| 个人 / <20 skill | 目录包 | 全量常驻描述 | 两层（desc→body） | 起步 |
| 团队 / 50–100 | 仓库 + CI | 分层 + 全量描述 | 三层 | 多数团队 |
| 平台 / 上千 | 服务化 + 版本库 | 检索 + 分层 | 三层 + 检索召回 | 大规模 |

**选择判据**：**先有「索引 + 描述质量 + 评测」三件，再谈规模** —— 没有评测的 skill 系统只是 prompt 仓库。

## 4. 坑与边界

- ⚠️ **方案缺环节** —— 施工图常见错误；六环节都要提到。
- ⚠️ **只做存储不做索引** —— 100 个 skill 没索引等于没有。
- ⚠️ **没有 owner 和版本** —— 没人维护、改坏了不知道。
- ⚠️ **权限靠自觉** —— `allowed-tools` 只是声明，执行时要走 D6 · 03 的授权判定。
- **边界**：权限判定归 D2 · 02 / 授权模型归 D6 · 03；上下文注入归 D5 · 07。

## 5. 面试问答

**Q：如果让你设计一套 Skill 系统，完整方案是什么？**

**A**：六个环节。存储：skills/<name>/ 目录包，SKILL.md + references/ + scripts/，版本化可评审；索引：单独的元数据表（name、desc、tags、group、owner），决定常驻还是检索；披露：四层 name → desc → body → references，逐层按需；权限：allowed-tools 最小工具集 + requires-sandbox，执行时走 D6 授权判定；评测：触发准确率、加载效率、任务效果提升三个维度；演进：版本号、owner、灰度、废弃与回归。关键决策：数量少全量常驻描述，多了加分层或检索；权限不能只靠声明，要机制层判定。

> **追问**：这套里最容易缺的是哪个环节？
> **A**：评测和最容易被漏 —— 没有评测的 skill 系统只是 prompt 仓库，改好改坏不知道；其次是演进（版本 / owner / 废弃），没有 owner 的 skill 半年后没人敢动。

## 6. 关联卡片

- [[02-渐进式披露的原理与实现]]
- [[05-上百个Skill怎么管-检索分层渐进披露]]
- [[09-Skill的权限与安全]]
- [[10-Skill的评测]]

## 待补 TODO

- [ ] 补架构图（存储/索引/披露/权限/评测/演进 六个方块）
- [ ] 补「Skill 治理流程」：提交 → 评审 → 灰度 → 上线
