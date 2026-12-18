# 浏览器自动化选型-DOM与视觉

> **一句话结论**：**确定性流程写 Playwright**（别用 AI 硬跑固定步骤）；需要自然语言理解再在 Playwright 上加 AI 层（TS → **Stagehand**，Python → **Browser Use**）；表单/纯视觉/桌面 → **Skyvern**（AGPL）或闭源 CUA + OmniParser 类组件；规模化并发与登录态 → **Steel 自托管**或 **Browserbase 托管**；**永远先解决沙箱、凭据与合规，再谈自动化成功率**。

- **深度**：★
- **所属**：industry / 08-浏览器自动化与计算机使用
- **依赖**：[[01-浏览器与CUA全景-自动化框架与模型]]、[[01-DOM操作vs视觉识别的取舍]]
- **后续**：[[04-长流程计算机使用的难点]]

---

## 0. 这个问题在问什么

「浏览器自动化方案怎么选？直接上 Browser Use？我们 To C 站点没有被封怎么办？截图点击太慢又贵怎么办？」—— 需要给出从**流程确定性、交互形态（DOM/视觉）、语言、自托管合规、规模**到**验证与兜底**的完整答案。

## 1. 核心框架

```
浏览器自动化选型漏斗

① 流程是确定性的吗？  固定步骤 → Playwright（最简单最可靠）；AI 只做异常兜底
      ↓ 需要自然语言泛化
② 界面有稳定 DOM 吗？  有 → DOM + LLM（Stagehand/Browser Use）
      无（Canvas/桌面/远程） → 视觉（Skyvern / OmniParser + 模型 / 闭源 CUA）
      ↓
③ 语言与生态？  TypeScript → Stagehand；Python → Browser Use；跨端/中文 → Midscene
      ↓
④ 部署与合规？  必须自托管 → Steel + 自建 Playwright 集群；可托管 → Browserbase
      数据出域/凭据归属/审计要逐条确认
      ↓
⑤ 验证 成功率 · 步数 · 每任务成本 · p95 时长 · 重试/人工接管率 · 绕过风控=禁止
```

**对比矩阵**

| 维度 | Playwright 直写 | Browser Use | Stagehand | Skyvern | Midscene | 闭源 CUA |
|---|---|---|---|---|---|---|
| 范围 | 固定流程 | 通用任务 | 混合（代码+AI） | 工作流/表单 | 测试/多端 | 通用 GUI |
| 确定性 | **最高** | 低—中 | 中—高（可缓存） | 中 | 中 | 低—中 |
| 语言 | Py/TS/Java | Python | TypeScript | Python | TS | API |
| 视觉 | 需要自己接 | 支持 | 支持（vision 选项） | **视觉为主** | 视觉为主 | 原生 |
| 许可 | Apache-2.0 | MIT | MIT | **AGPL-3.0** | MIT | 商业 |
| 自托管 | 是 | 是 | 是（本地） | 是 | 是 | 否 |
| 成本/步 | 极低 | 中（LLM+DOM/图） | 中（可缓存降本） | 高（视觉多模态） | 中—高 | 中—高 |
| 何时不用 | 站点频繁变且任务开放 | 严格 SLO/高并发固定流程 | Python 团队/非 TS | 禁止 AGPL 或成本敏感 | 生产 Agent 长期任务 | 私有化/离线 |

## 2. 最小模板

```python
def choose_browser_stack(*, known_flow: bool, lang: str = "python",
                         self_host: bool = True, fleet: bool = False,
                         accept_source_available: bool = False,
                         visual_only: bool = False) -> str:
    if known_flow and not visual_only:
        return "playwright（确定性脚本 + AI 仅作异常兜底）"
    if visual_only:
        if accept_source_available:
            return "skyvern（AGPL，视觉工作流）或 Midscene（MIT）"
        return "闭源 CUA，或自建 OmniParser 类组件 + 模型"
    if fleet:
        return "steel-browser 自托管浏览器集群" if self_host else "browserbase 托管浏览器"
    if lang == "ts":
        return "stagehand（MIT，TS-first；可接 Browserbase）"
    if lang == "python":
        return "browser-use（MIT）"
    return "playwright + browser-use（异常兜底）"


assert choose_browser_stack(known_flow=True).startswith("playwright")
assert choose_browser_stack(known_flow=False, visual_only=True, accept_source_available=True).startswith("skyvern")
assert choose_browser_stack(known_flow=False, visual_only=True, accept_source_available=False).startswith("闭源 CUA")
assert choose_browser_stack(known_flow=False, fleet=True, self_host=True).startswith("steel-browser")
assert choose_browser_stack(known_flow=False, fleet=True, self_host=False).startswith("browserbase")
assert choose_browser_stack(known_flow=False, lang="ts").startswith("stagehand")
assert choose_browser_stack(known_flow=False, lang="python").startswith("browser-use")
print(choose_browser_stack(known_flow=False, lang="ts", fleet=True, self_host=True))
```

## 3. 变体与权衡

| 组合方案 | 组成 | 优点 | 代价 | 何时不用 |
|---|---|---|---|---|
| 确定性优先 | Playwright + storageState + 检查点 | 快、稳、便宜、可 CI | 站点改版要维护选择器 | 任务开放、需要理解自然语言 |
| 混合（推荐） | Playwright 主干 + Stagehand/Browser Use 兜底难步骤 | 成本与鲁棒性兼顾 | 两套调试链路；需要路由判断 | 团队没有前端自动化经验 |
| 视觉工作流 | Skyvern / Midscene | 不依赖 DOM、对改版鲁棒 | 慢、贵；AGPL（Skyvern）；坐标误差 | 高频批量、成本敏感 |
| 托管浏览器 | Browserbase + Stagehand | 并发/代理/会话/回放开箱 | 出域、计费、锁定 | 数据合规或需私有化 |
| 自建浏览器池 | Steel + Kubernetes | 可控、可审计、可扩 | 运维 Chromium 内存/僵尸进程/升级 | 小团队、低并发 |

**POC 验收（两周）**

- 选 10 个真实任务（含登录态、动态加载、错误路径、需人工判断的边界）。
- 指标：任务成功率、平均步数、p95 时长、单任务成本、失败可诊断率（看 trace 能否定位）、人工接管率。
- 合规：目标站许可/robots、凭据存储、数据留存与删除、是否需要沙箱隔离。

## 4. 坑与边界

- **用 AI 跑固定流程是过度设计**：每步都调模型既慢又贵且不稳定；固定操作写代码，只把「不确定」交给模型。
- **纯视觉成本**：截图多模态 token + 几秒延迟，长流程成本可能是 DOM 方案的 5–10 倍（数量级估算，需实测）；先算单任务成本。
- **登录态与接手**：验证码/2FA 走人工接管或官方 API，**不要写绕过方案**；storageState/cookie 加密保存，按租户隔离。
- **网页是提示注入入口**：页面内容可能包含诱导指令，Agent 执行前应有权限约束与人工确认高危操作（回 D6 注入防线）。
- **许可**：Skyvern AGPL-3.0；Notte SSPL；OmniParser 仓库 CC-BY-4.0；生产自托管前让法务确认。
- **可靠性**：长流程失败率随步数累积；用检查点、幂等动作、重试上限、人工接管与恢复。

## 5. 面试问答

**Q1：浏览器 Agent 你们为什么不用纯视觉？**
A：成本与延迟：每步截图+多模态调用显著贵于 DOM 文本；而且坐标点击有分辨率/动态布局误差，调试难。常规网页用 Playwright + DOM 定位，视觉只处理 Canvas/无 DOM/桌面场景。
- 追问：什么时候必须视觉？→ 远程桌面/客户端软件、Canvas 游戏/图表、强 DOM 混淆且行为无法用选择器表达时；且要加人工确认。

**Q2：让你两周内上线一个网页自动化 Agent，你怎么做？**
A：第一天梳理流程，确定哪些步骤确定性可脚本化（70–80%）；用 Playwright 写主干并加 trace/截图；剩下需要理解或易变的步骤接 Stagehand/Browser Use 兜底；补充失败重试、人工接管、凭据加密；跑 10 条任务回归，达标再灰度。全程在隔离沙箱与最小权限下跑。
- 追问：上线后站点改版怎么发现？→ 定时回归任务 + 失败率/选择器命中率告警 + trace 定位；选择器用 role/testid 而非易变 CSS 路径。

**Q3：Browserbase/Steel 这类浏览器基础设施什么时候值得上？**
A：并发浏览器会话多、需要代理与登录态管理、或需要会话回放时，自建 Chromium 集群的运维（内存/僵尸/升级/代理）会拖垮小团队；此时用托管（Browserbase）或用 Steel 自建 API 化。低并发或严格合规则用本地 Playwright。
- 追问：数据风险怎么控？→ 确认会话视频/请求日志的存储与保留策略，敏感站点不开启全量记录；优先自托管或签 DPA。

## 6. 关联卡片

- 原理：[[01-DOM操作vs视觉识别的取舍]]、[[03-浏览器自动化的可靠性问题]]、[[04-长流程计算机使用的难点]]、[[05-登录与认证的处理]]
- 同层：[[01-浏览器与CUA全景-自动化框架与模型]]、[[01-沙箱生态全景-公司与开源项目]]、[[02-授权选型-OAuth连接器与策略引擎]]
- 落地：[[02-计算机使用的实现-截图动作循环]]、[[07-计算机使用的评测-OSWorld类]]

## 待补 TODO

- [ ] 补 10 个真实任务的 POC 模板与成本表
- [ ] 补 Stagehand 的 act/extract/observe 最小可运行示例（TypeScript）
- [ ] 补反爬合规检查清单（不与绕过手法挂钩，只列「应停手并改官方 API」的信号）
