# 08-浏览器自动化与计算机使用 · 子域 AGENTS

> 遵循 `../AGENTS.md`；下面是本赛道**专有**约束。

## 硬约束

1. **分四层写**：自动化底座（Playwright/Puppeteer/Selenium）、AI 浏览器 Agent（Browser Use/Stagehand/Skyvern/Midscene/Notte）、托管浏览器基础设施（Browserbase/Steel 等）、视觉 GUI 模型/组件（OmniParser/UI-TARS）。不要混成一张「浏览器工具」表。
2. **许可证精确**：Skyvern 是 **AGPL-3.0**；Notte 是 **SSPL-1.0**（源码可用，非 OSI）；OmniParser 仓库为 **CC-BY-4.0**（模型许可另看）；UI-TARS 仓库已归档（Apache-2.0），但 UI-TARS-desktop 仍活跃；Playwright/Puppeteer/Selenium/Steel/Midscene/Browser Use/Stagehand 分别为 Apache-2.0 或 MIT。
3. **合规红线**：不写绕过验证码、反爬、登录墙、风控的具体手法或代码；只写「需要人工接管/官方 API/授权」这类工程方案；必须提醒目标站 ToS 与自动化条款。
4. **可靠性数字标注口径**：成功率、steps 数必须写「厂商宣称/特定基准（日期）」；不要声称「某工具能自动完成 90% 网站」。
5. **必须写成本与延迟**：每步截图/多模态调用的 token 与时间成本；长流程失败率放大。
6. **必须写调试与回放**：trace、视频、截图、DOM 快照与重放；没有可观测性的浏览器 Agent 不可运维。
7. **代码**：决策函数覆盖「确定性脚本 / TS 团队 / Python 自托管 / 托管浏览器集群 / 接受 AGPL」等输出。
