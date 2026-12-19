# Anthropic_2025_agent-skills

> 类型：官方文档（一手定义）
> 一手出处：Anthropic Agent Skills 官方文档（docs.claude.com / Anthropic 工程博客，2025-10 随 Agent Skills 发布）
> 对应卡片：[[01-Skill是什么-与MCP与Rule的边界]]]]、[[02-渐进式披露的原理与实现]]]]、[[03-为什么能省token-量化分析]]]]、[[04-Skill的字段设计]]]]；分级：P0
> 精读日期：2026-12-19

## 一句话结论
Agent Skills 是**"渐进式披露"的工程封装**：常驻上下文只放一行 name + description，模型判断相关时才读完整的 SKILL.md 与附件脚本。

## 核心机制
- **Skill = 文件夹 + SKILL.md**：SKILL.md 带 YAML frontmatter（至少 name、description），正文是过程性知识与步骤；可附脚本/模板/参考资料文件。
- **三级加载**：① 启动时只加载所有 skill 的 name/description 元数据；② 命中后加载 SKILL.md 正文；③ 执行中按需读取附件（如脚本、参考表）。
- **触发靠描述**：description 要写清"做什么 + 什么时候用"，它是唯一常驻上下文、负责路由的信息。
- **可执行资产**：Skill 可带确定性脚本，让模型调脚本而不是现场生成代码，稳定且省 token。
- **与 MCP/Rule 的边界**：MCP 提供工具/资源连接，Rules/系统提示约束始终生效的行为，Skill 是按需加载的过程知识。

## 数据与实验
- 官方未给出可引用的 token 节省百分比（具体数字：**待核实**，多为社区估算）；可对照本仓 `deep-dives/D7-工具与协议生态/code/05_skills_progressive.py` 的量化演示（64 个技能索引 vs 全量正文）。

## 可迁移到工程的结论
- 多技能系统省 token 的关键不是"写得短"，而是**索引只放描述、正文按需加载**；每任务至多加载 1–2 个正文（`05_skills_progressive.py`）。
- 索引描述质量直接决定路由准确率：去掉描述后只靠 skill 名称几乎匹配不上任务。
- Skill 的正文和脚本要版本化并进评审；Skill 也是注入面（恶意 Skill 描述可诱导调用），需权限与来源治理（D6）。

## 局限与反驳
- 模型路由可能选错 Skill；需要 top-3 候选或让模型确认，且错误加载会浪费 token。
- 当技能数到几百个时，仅靠模型"自己看 description"选择会退化，需先做检索再给候选（D7·05）。
