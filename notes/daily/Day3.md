# Day 3 · M03 工具调用、协议与 Skills

> 日期：____  ·  模板见 `../../templates/每日日志模板.md`

## 今日目标
- 掌握 Function Calling 原理与工具 schema 设计（ACI）
- 掌握 MCP：三种原语、传输、Server 开发
- 说清 FC / MCP / Skill / Subagent 四者边界（2026 重灾区）

## 任务清单
- [ ] 读 MCP 官方规范（一手）+ Anthropic 工具提示工程附录
- [ ] 写卡片 01（FC 原理）、02（schema 设计）、05（MCP 原理）
- [ ] 写 `code/M03/mcp_server.py` —— 2 个 tool + 1 个 resource，能被真实 client 连上
- [ ] 写卡片 08（四者边界）、09（Skills 与渐进式披露）、10（大规模工具集治理）
- [ ] 写 `code/M03/tool_output_trim.py` —— 一万行日志的裁剪/分页/落盘
- [ ] 刷面试题链 2（22 题，Skills 那 9 题必过）

## 今日产出
- 卡片：`docs/M03-工具调用协议与Skills/`
- 代码：`code/M03/`
- 项目 B 启动：`projects/B-mcp-knowledge-agent/`

## 验收
- [ ] MCP Server 能被真实 client 连接并调用
- [ ] 画出 FC / MCP / Skill / Subagent 四层图 + 各举一例
- [ ] 回答"上百个 skill 怎么管"，给出至少 3 种方案与权衡

## 今晚主线时段 · T2 Runtime 深化

> 主线比模块更重要，见 `docs/tracks/README.md`

**目标**：工具策略管道：校验 → 权限 → 审批 → 沙箱 → 裁剪 → 审计

- [ ] 推进主线专题卡
- [ ] 跑 `code/tracks/` 对应实现
- [ ] 记一条「用这条主线定位到的真实问题」

## 今日复盘
### 能解释清楚什么
1.
2.
3.

### 还解释不了什么
1.
2.

### 踩到的坑
-
