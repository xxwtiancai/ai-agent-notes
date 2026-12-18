# 用Markdown文件传递任务的问题

> **一句话结论**：Markdown 文件**适合给人看**，**不适合当任务协议** —— 问题在**歧义（自由文本）/ 无结构化校验 / 错误难传播 / 没有版本与幂等 / 并发覆盖 / 无确认回执**；它能用的场景是**传递参考材料**或**人看的工作交接**；要改进就加**front-matter 结构化头 + 固定章节 + 校验**。

- **深度**：★★
- **所属**：[[D8-多智能体系统]] / 03-通信与协议
- **依赖**：[[02-独立JSON消息异步通信]]
- **后续**：[[04-主Agent怎么知道子Agent完成了]]

---

## 0. 这个问题在问什么

「用一个 Markdown 文件给子 Agent 派任务行不行？」—— 面经 7.8 的变体；要列出问题并给改进方案。

## 1. 核心框架

```
为什么 Markdown 当协议会出问题（六个）

  ① 歧义       自然语言任务描述，每个子 Agent 理解不同
  ② 不可校验   没有 schema，没法程序化检查必填/字段（验收标准？deadline？）
  ③ 错误传播   自由文本错了看不出来，一路传下去（见 02 子域 08 卡）
  ④ 无版本     文件改了没人知道；旧 Agent 读新文件出错
  ⑤ 无幂等     重复投递 = 重复执行（文件名不是幂等键）
  ⑥ 并发覆盖   多个 Agent 写同一文件 → 后写覆盖先写
```

**问题 → 改进对照表**

| 问题 | 改进 | 够不够 |
|---|---|---|
| 歧义 | 头部加 front-matter：task_id / goal / acceptance / deadline | 部分解决 |
| 不可校验 | 固定章节标题 + 校验器（必须含某几节） | 部分解决 |
| 无版本 | front-matter 加 `schema_version` / `rev` | 可 |
| 无幂等 | front-matter 加 task_id，消费端去重 | 可 |
| 并发覆盖 | 每任务独立文件（按 task_id 命名）+ 写锁 | 可 |
| 无回执 | 配套状态文件 / 消息（别只靠文档） | 需另加机制 |

**何时可用**：参考材料（政策文档、示例、长背景）；**人看**的交接说明；任务本身需要**长文本上下文**作为附件。

## 2. 最小模板

```python
import re

REQUIRED_FM = ("task_id", "goal", "acceptance", "deadline", "schema_version")

def parse_front_matter(md: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---\n", md, re.S)
    if not m:
        return {}
    fm = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip()
    return fm

def validate_md_task(md: str) -> list[str]:
    fm = parse_front_matter(md)
    if not fm:
        return ["缺少 front-matter，无法解析"]
    return [f"缺少 {k}" for k in REQUIRED_FM if not fm.get(k)]

good = "---\ntask_id: t1\ngoal: 审核退款\nacceptance: 返回通过与否\ndeadline: 2026-01-01\nschema_version: 1.0\n---\n\n正文…"
assert validate_md_task(good) == []
bad = "# 任务：帮我看看这个订单\n随便处理一下"
assert validate_md_task(bad) == ["缺少 front-matter，无法解析"]
print(parse_front_matter(good)["goal"])
```

## 3. 变体与权衡

| 方式 | 适合 | 不适合 | 何时用 |
|---|---|---|---|
| 纯 Markdown | 参考材料 / 人读 | 任务协议 | 只是附件 |
| Markdown + front-matter | 半结构化任务 | 高并发 / 强校验 | 小团队过渡 |
| JSON 任务 + Markdown 附件 | 结构化 + 长文本 | 多一层 | 推荐组合 |
| 事件消息（队列） | 异步 / 可靠 | 需要读长文时 | 任务派发 |

**选择判据**：**「子 Agent 要程序化地判断任务合不合规吗？」** —— 要，就必须结构化（JSON）；Markdown 只做附件。

## 4. 坑与边界

- ⚠️ **只批评不给改进** —— 施工图常见错误；每条问题要配改进。
- ⚠️ **拿 Markdown 当唯一协议** —— 没校验、没幂等、没回执。
- ⚠️ **多 Agent 写同一文件** —— 后写覆盖；按 task_id 拆文件。
- ⚠️ **没版本** —— 改了模板旧 Agent 直接解析错。
- **边界**：结构化消息见 [[02-独立JSON消息异步通信]]；完成信号见 [[04-主Agent怎么知道子Agent完成了]]。

## 5. 面试问答

**Q：用 Markdown 文件给子 Agent 传任务有什么问题？**

**A**：六个问题：歧义（自由文本，不同 Agent 理解不同）、不可校验（没有 schema，验收标准 / deadline 可能没写）、错误传播（错了看不出来）、没有版本、没有幂等（重读同一文件可能重复执行）、并发写覆盖（多个 Agent 写同一文件）。改进：front-matter 放 task_id / goal / acceptance / deadline / schema_version，固定章节并校验，按 task_id 拆文件，配状态文件或消息做回执。它能用的场景是参考材料与人看的工作交接，不是任务协议；正经的做法是「JSON 任务 + Markdown 附件」。

> **追问**：什么时候 Markdown 足够？
> **A**：只传递不要求机检的长文本资料时 —— 政策文档、示例、背景说明；任务本身的字段（认领、截止、幂等、验收）还是交给结构化消息。

## 6. 关联卡片

- [[02-独立JSON消息异步通信]]
- [[01-子Agent交互协议设计]]
- [[08-任务拆分阶段的错误传播]]

## 待补 TODO

- [ ] 补「front-matter 校验器」的完整规则表
- [ ] 补按 task_id 拆文件的目录约定
