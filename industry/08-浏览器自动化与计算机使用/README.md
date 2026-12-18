# 08-浏览器自动化与计算机使用

> **定位**：浏览器是 Agent 最重要的「手」。谁在做自动化底座（Playwright/Puppeteer/Selenium）、谁在做 AI 浏览器 Agent（Browser Use、Stagehand、Skyvern、Midscene）、谁在做托管浏览器基础设施（Browserbase、Steel）、以及 GUI 视觉模型组件（OmniParser、UI-TARS）。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-浏览器与CUA全景-自动化框架与模型.md` ◆
- [x] `02-浏览器自动化选型-DOM与视觉.md` ★

## 一句话结论

**确定性流程永远用 Playwright（Microsoft，Apache-2.0）**；需要自然语言泛化时在 Playwright 之上加 AI 层：**Stagehand**（MIT、TS-first，act/extract/observe）、**Browser Use**（MIT、Python、社区最大）、**Skyvern**（AGPL、视觉工作流）、**Midscene**（MIT、字节、中文/移动端）；规模化生产用 **Steel（Apache-2.0 自托管）或 Browserbase（托管）**；**纯视觉 GUI 模型（OmniParser/UI-TARS）是组件，不是开箱产品**。

## 本赛道要能回答的三问

1. 谁在做：Microsoft（Playwright、OmniParser）、Google（Puppeteer）、Selenium 社区、Browser Use、Browserbase（Stagehand）、Skyvern、Steel、字节（Midscene、UI-TARS）、Notte；托管的 Browserbase/Hyperbrowser/Browserless/Anchor。
2. 各方案优势：Playwright 的稳定性与 trace、Browser Use 的开源生态与 Python、Stagehand 的「代码 + AI」混合与确定性缓存、Skyvern 的视觉表单工作流、Steel 的浏览器 API 自托管、Midscene 的中文与多端。
3. 怎么选：流程是否确定 → 语言（Python/TS）→ 是否必须自托管 → 是否接受 AGPL/SSPL → 是否需要浏览器集群（反封、并发、登录态）→ 可视化调试与回放。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 项目状态/许可证截至 2026-12-18

## 关联

- 原理卡：D7 [[01-代码执行沙箱的选择]]、D7 [[03-浏览器自动化的可靠性问题]]、D10 [[01-DOM操作vs视觉识别的取舍]]、D10 [[05-登录与认证的处理]]
