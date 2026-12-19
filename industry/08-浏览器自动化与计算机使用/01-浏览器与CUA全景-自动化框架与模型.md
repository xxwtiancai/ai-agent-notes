# 浏览器与 CUA 全景-自动化框架与模型

> **一句话结论**：浏览器赛道分四层 —— **自动化底座**（Playwright、Puppeteer、Selenium）、**AI 浏览器 Agent**（Browser Use、Stagehand、Skyvern、Midscene、Notte）、**浏览器基础设施**（Steel 开源、Browserbase 等托管）、**视觉 GUI 组件**（OmniParser、UI-TARS）；**底座最稳，AI 层最热，视觉最贵**，生产通常是「Playwright + AI 兜底 + 沙箱/隔离」。

- **深度**：◆
- **所属**：industry / 08-浏览器自动化与计算机使用
- **依赖**：[[01-DOM操作vs视觉识别的取舍]]、[[03-浏览器自动化的可靠性问题]]
- **后续**：[[02-浏览器自动化选型-DOM与视觉]]

---

## 0. 这个问题在问什么

「浏览器 Agent 你们用什么？Browser Use 还是 Stagehand？为什么不全用视觉？」—— 面试官考的是：你能否区分底座、Agent SDK、托管基础设施与视觉模型，知道 DOM vs 视觉的取舍、可靠性与合规边界，以及生产中怎么兜底。

## 1. 核心框架

```
浏览器 / 计算机使用四层地图

  视觉 GUI 模型与组件       OmniParser（屏幕解析）· UI-TARS（GUI 模型+桌面）
                             闭源参照：Claude computer use · OpenAI CUA · Gemini computer use
        ▲ 元素/动作空间
  AI 浏览器 Agent           Browser Use(Python, MIT) · Stagehand(TS, MIT) · Skyvern(视觉工作流, AGPL)
                            Midscene(字节, MIT) · Notte(SSPL)
        ▲ 会话/并发/代理
  浏览器基础设施            自托管：Steel(Apache-2.0) · 自建 Playwright 集群
                            托管：Browserbase · Browserless · Hyperbrowser · Anchor
        ▲
  自动化底座                Playwright(Microsoft, Apache-2.0) · Puppeteer(Google) · Selenium(W3C)
```

**A. 自动化底座（确定性、快、可测试）** — ★ 与状态：GitHub API 2026-12-18

| 项目 | 维护方 | 许可证 | 核心优势 | 软肋 / 状态 |
|---|---|---|---|---|
| Playwright ★102.8k | Microsoft | Apache-2.0 | 多引擎（Chromium/Firefox/WebKit）、auto-wait、trace viewer、codegen、并行测试 | 只是自动化库，无 LLM 规划；不是反检测工具 | 活跃 |
| Puppeteer ★96.0k | Google（Chrome DevTools） | Apache-2.0 | 与 Chrome/CDP 深度集成、Node 生态大 | 以 Chromium 为主、跨浏览器弱 | 活跃 |
| Selenium ★34.7k | Software Freedom Conservancy | Apache-2.0 | WebDriver 标准、多语言/多浏览器/企业存量最大 | 慢、flaky 偏多、现代开发体验弱于 Playwright | 活跃 |

**B. AI 浏览器 Agent（自然语言 → 动作）**

| 项目 | 维护方 | 许可证 | 路线 | 核心优势 | 软肋 / 状态 |
|---|---|---|---|---|---|
| Browser Use ★123.8k | Browser Use | MIT | Python，LLM + 浏览器（DOM/截图混合） | 社区最大、模型可选、任务泛化强 | 稳定性随站点变化；长流程需重试/权限/成本控制；需配沙箱 |
| Stagehand ★26.4k | Browserbase | MIT | TS SDK，在 Playwright 之上 act/extract/observe，代码与 AI 混合 | 确定性 + AI 兼顾、可缓存动作、与 Playwright 共存、调试友好 | TS 优先；托管与高级特性绑 Browserbase |
| Skyvern ★23.7k | Skyvern | **AGPL-3.0** | 视觉 + LLM 的工作流自动化 | 视觉理解对 DOM 变化鲁棒、表单/流程场景 | AGPL；本地需 LLM/视觉模型，资源重 |
| Midscene ★16.0k | 字节跳动 Web Infra | MIT | 自然语言 UI 自动化（Web/移动端），视觉 | 中文生态、测试友好、多端 | 偏测试/自动化 SDK，生产 Agent 要自封装 |
| Notte ★2.1k | Notte | **SSPL-1.0** | 浏览器 Agent 平台/框架 | 平台化：会话、工具、云 | SSPL 非 OSI；社区小 |

**C. 浏览器基础设施（并发、登录态、代理、回放）**

| 方案 | 维护方 | 许可/形态 | 核心优势 | 代价 / 何时不用 |
|---|---|---|---|---|
| Steel Browser ★8.1k | Steel | Apache-2.0，可自托管 | 开源浏览器 API、会话/上下文管理，可自建集群 | 要自己运维 Chromium 池、内存与代理 |
| Browserbase | Browserbase | 商业托管 | 免运维、反封网络、会话回放、与 Stagehand 一体 | 闭源 SaaS、按用量/代理计费、数据出域 |
| Browserless / Hyperbrowser / Anchor | 各公司 | 商业托管 | 并发浏览器集群与代理 | 同上；按需对比价格与合规 |

**D. 视觉 GUI 组件 / 模型（给纯视觉路线用）**

| 项目 | 维护方 | 许可证 | 定位 | 优势 | 软肋 / 状态 |
|---|---|---|---|---|---|
| OmniParser ★25.7k | Microsoft | 仓库 CC-BY-4.0（模型许可以官方为准） | 屏幕截图解析（可交互元素检测 + 图标描述） | 纯视觉 GUI Agent 常用前置组件、社区认可 | 只是解析组件，要自接规划模型与执行 | 活跃 |
| UI-TARS ★11.7k（desktop ★39.6k） | 字节跳动 | Apache-2.0 | 端到端 GUI Agent 模型 + 桌面应用 | 原生 GUI 操作模型、桌面端可体验 | 主模型仓库已归档（2026），后续以产品线为准（以官方仓库公告为准）；推理要 GPU | 归档/产品化 |
| 闭源参照：Claude computer use、OpenAI CUA、Gemini computer use | Anthropic / OpenAI / Google | 商业 | 模型+工具 API | 开箱、持续迭代 | 闭源、按 token、受地区与策略限制 |

## 2. 最小模板

```python
# 浏览器工具目录（2026-12-18 快照）
BROWSER = {
    "playwright":  {"layer": "base",  "langs": ["py", "ts", "java"], "license": "Apache-2.0", "ai": False, "self_host": True, "state": "active"},
    "puppeteer":   {"layer": "base",  "langs": ["js"],              "license": "Apache-2.0", "ai": False, "self_host": True, "state": "active"},
    "browser-use": {"layer": "agent", "langs": ["py"],              "license": "MIT",        "ai": True,  "self_host": True, "state": "active"},
    "stagehand":   {"layer": "agent", "langs": ["ts"],              "license": "MIT",        "ai": True,  "self_host": True, "state": "active"},
    "skyvern":     {"layer": "agent", "langs": ["py"],              "license": "AGPL-3.0",   "ai": True,  "self_host": True, "state": "active"},
    "midscene":    {"layer": "agent", "langs": ["ts"],              "license": "MIT",        "ai": True,  "self_host": True, "state": "active"},
    "notte":       {"layer": "agent", "langs": ["py"],              "license": "SSPL-1.0",   "ai": True,  "self_host": True, "state": "active"},
    "steel":       {"layer": "infra", "langs": ["any"],             "license": "Apache-2.0", "ai": False, "self_host": True, "state": "active"},
}
OSI = {"MIT", "Apache-2.0", "AGPL-3.0", "BSD-3-Clause"}


def pick(*, layer=None, lang=None, osi_only=True):
    return sorted(
        k for k, v in BROWSER.items()
        if (layer is None or v["layer"] == layer)
        and (lang is None or lang in v["langs"])
        and (not osi_only or v["license"] in OSI)
    )


assert pick(layer="agent", lang="py", osi_only=True) == ["browser-use", "skyvern"]
assert "notte" not in pick(osi_only=True)                 # SSPL 不是 OSI
assert pick(layer="agent", lang="ts", osi_only=True) == ["midscene", "stagehand"]
assert pick(layer="base", lang="py") == ["playwright"]
print("TS + OSI 的 AI 浏览器层:", pick(layer="agent", lang="ts"))
```

## 3. 变体与权衡

| 路线 | 代表 | 优势 | 代价 | 何时不用 |
|---|---|---|---|---|
| 纯 Playwright 脚本 | Playwright | 确定性、可回放、快、成本低；CI 可靠 | 站点改版就坏；不会泛化 | 流程经常变、需要理解自然语言 |
| DOM + LLM 混合 | Stagehand、Browser Use | 保留确定性操作，难处理处才调模型 | 仍依赖 DOM/选择器；每步 LLM 成本 | 纯视觉/Canvas/无 DOM 的界面 |
| 纯视觉 | Skyvern、OmniParser + 模型 | 不依赖 DOM、抗改版、可操作桌面 | 贵、慢、坐标误差；截图分辨率影响大 | 高频批量任务（成本高） |
| 托管浏览器设施 | Browserbase、Steel | 并发、代理、登录态、回放开箱 | 费用/出域/锁定；自托管要运维芯片池 | 数据不能出域、QPS 极大 |
| 闭源 CUA | Claude computer use 等 | 开箱、能力持续更新 | 闭源、策略与地区限制、按量费 | 需私有化/离线 |

## 4. 坑与边界

- **浏览器 ≠ 安全沙箱**：访问不可信网页的浏览器必须在隔离环境里跑（见 D6 沙箱与注入防线）；网页内容是不可信输入，能诱导 Agent 执行操作（间接提示注入）。
- **反爬与 ToS**：不绕过验证码/风控/登录墙；自动化前看目标站条款，优先官方 API；账号操作需最小权限与人工接管。
- **可靠性**：长流程失败率随步数指数上升；关键步骤用确定性定位（data-testid/角色/URL）、失败截图与重试、状态检查点。
- **成本**：每步一张截图 + 多模态调用可能数倍于文本；批量任务优先 DOM，视觉仅兜底。
- **登录态与凭据**：storageState/cookie 要加密托管，不能进 prompt/仓库；多租户必须会话隔离。
- **可观测**：至少记录每步动作、截图、DOM 快照、网络错误与最终状态；没有回放就无法排查。
- **状态与许可**：Notte 是 SSPL、Skyvern 是 AGPL、UI-TARS 主仓库已归档；选型前核对。

## 5. 面试问答

**Q1：Browser Use、Stagehand、Playwright 是什么关系？**
A：Playwright 是底层自动化库（确定性、稳定、快）；Browser Use/Stagehand 是在浏览器之上加 LLM 规划与动作生成的 Agent SDK。Stagehand 明确在 Playwright 之上做 act/extract/observe，代码与 AI 可混用；Browser Use 是 Python 的另一条栈。生产中常用 Playwright 写固定步骤 + AI 处理异常分支。
- 追问：为什么不全交给 AI？→ 成本（每步 LLM/截图）、延迟与不可预测性；关键路径用确定性代码，AI 只做泛化与兜底。

**Q2：DOM 定位和视觉定位怎么选？**
A：有稳定 DOM 的网页优先 DOM（便宜、准、可测试）；Canvas/远程桌面/强反自动化的界面用视觉；混合做法是 OmniParser 类组件先解析元素，再让模型在结构化元素上选择动作。视觉不是银弹，坐标误差与分辨率敏感性需要人工兜底。
- 追问：视觉路线怎么控制成本？→ 降低截图频率、只在关键步骤截图、对稳定区域缓存、用更小的视觉模型做元素定位。

**Q3：浏览器 Agent 怎么做到生产可靠？**
A：四件事：沙箱隔离与最小权限、确定性步骤 + AI 兜底、失败可恢复（检查点/幂等/人工接管）、完整 trace（动作/截图/网络/Console）。再用回归集持续测成功率。长流程任何一环缺一都会在线上放大。
- 追问：失败时怎么诊断？→ 看每步截图与动作日志、DOM 变化、网络失败；对应 D4 的轨迹排查方法。

## 6. 关联卡片

- 原理：[[01-DOM操作vs视觉识别的取舍]]、[[03-浏览器自动化的可靠性问题]]、[[04-长流程计算机使用的难点]]、[[05-登录与认证的处理]]
- 同层：[[02-浏览器自动化选型-DOM与视觉]]、[[01-沙箱生态全景-公司与开源项目]]
- 落地：[[02-计算机使用的实现-截图动作循环]]（D7）

## 待补 TODO

- [ ] 补 Browser Use / Stagehand / Skyvern 在同一站点任务上的成功率/成本对比实验
- [x] 口径：UI-TARS 仓库归档与后续去向以官方仓库 README/公告为准
- [x] 口径：国内托管浏览器/云手机选项以各厂商官网（访问日期）为准，本表不固化
