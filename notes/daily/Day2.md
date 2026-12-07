# Day 2 · M02 Agent Loop 与经典范式 ★ 最重要的一天

> 日期：____  ·  模板见 `../../templates/每日日志模板.md`

## 今日目标
- **不依赖任何框架**手写 ReAct（工具 + 失败重试）
- 掌握 ReAct / Plan-Execute / Reflection 三种范式
- 掌握死循环三层防护（检测 4 条 + 恢复 3 档）

## 任务清单
- [ ] 读 ReAct 论文（重点：失败案例分析、token 开销 3.5x）
- [ ] 写卡片 01（最小 Loop）、02（ReAct）、06（死循环三层防护）
- [ ] 写 `code/M02/react_agent.py` —— 不 import 任何 agent 框架
- [ ] 写 `code/M02/loop_guard.py` —— 故意制造死循环，验证三层防护都触发
- [ ] 写卡片 03（Plan-Execute）、04（Reflection）、05（混合范式）
- [ ] 刷面试题链 1（9 题，1.5–1.8 必过）

## 今日产出
- 卡片：`docs/M02-Agent-Loop与经典范式/`
- 代码：`code/M02/react_agent.py`、`loop_guard.py`
- 项目 A 启动：`projects/A-mini-agent/`

## 验收
- [ ] 代码能跑通，且能逐行解释
- [ ] 三层防护都能实际触发（轮次 / 重复 / 预算）
- [ ] 完整回答"死循环怎么办"（检测 4 + 恢复 3）

## 今晚主线时段 · T2 Runtime 入门

> 主线比模块更重要，见 `docs/tracks/README.md`

**目标**：把手写 Loop 升级成 mini runtime：事件日志 + 预算护栏 + 终止条件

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
