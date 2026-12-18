# Skill的字段设计

> **一句话结论**：Skill 字段分**三层**：**元数据（name / description / version / tags）→ 加载声明（要读什么、能用什么工具、要不要沙箱）→ 正文与附件**；**`description` 最关键** —— 它决定模型能不能在「只看到一行」时判断出该加载谁。

- **深度**：★★★
- **所属**：[[D7-工具与协议生态]] / 04-Skills系统设计
- **依赖**：[[03-为什么能省token-量化分析]]
- **后续**：[[05-上百个Skill怎么管-检索分层渐进披露]]、[[06-模型如何被引导调用一个Skill]]

---

## 0. 这个问题在问什么

「一个 Skill 要写哪些字段？」—— 要**字段表（字段 / 必填 / 作用 / 写法要求 / 示例）**，不是只列名字。

## 1. 核心框架

```
字段三层

  ① 元数据（常驻，决定「被不被选中」）
       name         必填   短横线命名，唯一      refund-review
       description  必填   「做什么 + 何时用」   退款审核流程；不用于查单
       version      建议   变更可追溯            1.2.0
       tags         可选   检索/分组用            [客服, 退款]
  ② 加载声明（决定「命中之后怎么用」）
       allowed-tools  可选  只允许用哪些工具     [search_orders, refund]
       requires-sandbox 可选 是否要沙箱执行脚本   true
       attach          可选  附件清单与何时读     references/policy.md
  ③ 正文 + 附件
       body（SKILL.md）  步骤 / 边界 / 示例
       scripts / references / templates
```

**字段表**

| 字段 | 必填 | 作用 | 写法要求 | 示例 |
|---|---|---|---|---|
| `name` | ✅ | 标识符 | 小写短横线，唯一、动词或名词短语 | `refund-review` |
| `description` | ✅ | 触发依据 | **做什么 + 何时用 + 不用于什么**，一行 | `退款审核流程；不用于查单与改价` |
| `version` | 建议 | 变更追踪 | 语义化版本 | `1.2.0` |
| `tags` | 可选 | 检索/分组 | 少量常用词 | `[客服, 退款]` |
| `allowed-tools` | 可选 | 最小工具集 | 只列该 skill 需要的 | `[search_orders, refund]` |
| `requires-sandbox` | 可选 | 执行声明 | 有脚本就必须为 true | `true` |
| `body` | ✅ | 正文 | 步骤 + 边界 + 示例 | 见下 |
| `references` | 可选 | 附件 | 正文里写明**何时读** | `references/policy.md` |
| `owner` | 可选 | 责任人 | 到人或团队 | `客服组` |

## 2. 最小模板

```python
REQUIRED = ("name", "description", "body")

def validate_skill(s: dict) -> list[str]:
    errs = []
    for k in REQUIRED:
        if not s.get(k):
            errs.append(f"缺少必填字段: {k}")
    d = s.get("description", "")
    if len(d) < 10 or "不用于" not in d:
        errs.append("description 必须写清『做什么』与『不用于什么』")
    if s.get("requires-sandbox") and not s.get("body", "").count("steps"):
        errs.append("声明需要沙箱但没有执行步骤说明")
    if s.get("references") and "references/" not in s.get("body", ""):
        errs.append("有附件但正文没有说明何时读")
    return errs

ok = {"name": "refund-review", "description": "退款审核流程；不用于查单",
      "body": "steps: 1) 查单 2) 核金额 3) 超 1000 人工确认；细节见 references/policy.md",
      "references": ["references/policy.md"], "requires-sandbox": True}
bad = {"name": "refund-review", "description": "退款", "body": "", "references": ["a.md"]}
assert validate_skill(ok) == []
assert len(validate_skill(bad)) >= 3
print(validate_skill(bad))
```

## 3. 变体与权衡

| 风格 | 字段多 | 可治理性 | 何时用 |
|---|---|---|---|
| 极简（name/desc/body） | 少 | 低 | 个人本地实验 |
| **带元数据 + 声明** | 中 | 高 | 团队共享 / 平台 |
| 加权限与审计声明 | 多 | 最高 | 企业级 |

**选择判据**：**`description` 决定「选得中」，`allowed-tools` 决定「调得对」，`requires-sandbox` 决定「跑得稳」** —— 三者必填或强建议。

## 4. 坑与边界

- ⚠️ **只列字段不给写法要求** —— 施工图常见错误；每个字段要写「怎么写」。
- ⚠️ **description 只写「做什么」** —— 没写「何时/不用于」，选不中或误选。
- ⚠️ **字段膨胀** —— 几十个字段反而没人维护；先保证 5 个核心字段。
- ⚠️ **忽略权限声明** —— 携带脚本的 skill 必须声明沙箱与允许工具（见 [[09-Skill的权限与安全]]）。
- **边界**：字段设计属于 Skill 侧；上下文加载实现归 D5 · 07；权限模型归 D6 · 03。

## 5. 面试问答

**Q：一个 Skill 应该有哪些字段？**

**A**：三层。元数据：`name`（小写短横线唯一）、`description`（做什么 + 何时用 + 不用于什么，一行，最关键 —— 常驻时模型就靠它决定加载谁）、`version`、`tags`。加载声明：`allowed-tools`（最小工具集）、`requires-sandbox`（有脚本必为 true）、`references`（附件并在正文写明何时读）。正文：步骤、边界、示例。字段不是越多越好，先保证 5 个核心字段能支撑选中、加载、安全执行。

> **追问**：为什么 description 要写「不用于什么」？
> **A**：因为只写「做什么」时相似 skill 会互相竞争（例如「退款流程」和「订单查询」都含订单词）；写上不用于什么能消歧，这是提高触发准确率最便宜的手段。

## 6. 关联卡片

- [[02-渐进式披露的原理与实现]]
- [[06-模型如何被引导调用一个Skill]]
- [[09-Skill的权限与安全]]

## 待补 TODO

- [ ] 补 Anthropic Agent Skills 官方字段对照（标文档版本与日期）
- [ ] 补 `allowed-tools` 与 D6 授权模型的映射字段
