# DOM操作vs视觉识别的取舍

> **一句话结论**：**DOM / 可访问性树精确、便宜但脆（结构变就断）**；**视觉通用但贵（图像 token）且会漂移**；取舍看**可靠性 / 成本 / 适用范围 / 维护性** —— 实践用**混合**：先 DOM，拿不到再视觉；**纯视觉只用于无 DOM 的界面（桌面软件 / Canvas）**。

- **深度**：★★★
- **所属**：[[D10-垂直Agent深潜]] / 02-浏览器与计算机使用
- **依赖**：[[09-人机协作的介入时机]]
- **后续**：[[02-动作循环-截图动作观察]]、[[03-可靠性问题-元素定位与时序]]

---

## 0. 这个问题在问什么

「用 DOM 还是用视觉？」—— 施工图要求**对照表（可靠性 / 成本 / 适用范围 / 维护性 / 何时不用）+ 混合方案 + 判断框架**。

## 1. 核心框架

```
两条路

  DOM / 可访问性树   给元素节点 + 属性（role / label / id）
                     精确、文本 token 便宜；但结构/class 变化即失效
  视觉（截图）       给像素 + 模型看位置
                     通用（任何画面）；但图像 token 贵、缩放/滚动会漂移

  混合（推荐）
    DOM 为主 → selector 找不到 / 命中多义 → 回退视觉
    视觉为主 → 有可访问性节点时优先用节点（更精确）
```

**对照表**

| 维度 | DOM / 无障碍树 | 视觉 |
|---|---|---|
| 可靠性 | 高（结构稳定时） | 中（受分辨率 / 滚动影响） |
| 成本 | 低（文本） | 高（图像 token） |
| 适用范围 | Web / 有语义树的桌面 | 任意界面 |
| 维护性 | 低（页面改就断） | 中（布局变需重新适应） |
| 何时不用 | Canvas / 无 DOM 的场景 | 有稳定语义树时 |

## 2. 最小模板

```python
def pick_locator(has_dom: bool, dom_stable: bool, many_matches: bool) -> str:
    if has_dom and dom_stable and not many_matches:
        return "dom"
    if has_dom and many_matches:
        return "dom_disambiguate_then_visual_fallback"
    return "visual"

assert pick_locator(True, True, False) == "dom"
assert pick_locator(True, True, True) == "dom_disambiguate_then_visual_fallback"
assert pick_locator(False, False, False) == "visual"

def locator_cost(n_nodes: int, use_visual: bool, img_tokens: int = 1500) -> int:
    return img_tokens if use_visual else n_nodes * 5      # 粗略：每节点约几 token

assert locator_cost(20, False) < locator_cost(20, True)
print(locator_cost(20, True), locator_cost(20, False))
```

## 3. 变体与权衡

| 策略 | 可靠 | 成本 | 何时用 |
|---|---|---|---|
| 纯 DOM | 中（脆） | 低 | 内部系统、可控页面 |
| 纯视觉 | 中 | 高 | Canvas / 游戏 / 无 DOM |
| **混合（DOM 优先）** | 高 | 中低 | 推荐 |
| 视觉 + DOM 复核 | 高 | 中 | 关键操作 |

**选择判据**：**「有没有稳定的语义树？」** —— 有就 DOM 优先，没有才视觉；混合必须有「回退」而不是二选一。

## 4. 坑与边界

- ⚠️ **只讲一种** —— 施工图常见错误；两条路都要对照。
- ⚠️ **忽略维护性** —— DOM 选择器会随页面改版断掉；要备份 selector + 视觉兜底。
- ⚠️ **以为视觉更便宜** —— 图像 token 往往比文本贵得多。
- ⚠️ **DOM 多义匹配直接点第一个** —— 点错目标；要消歧或回退。
- **边界**：动作循环见 [[02-动作循环-截图动作观察]]；可靠性问题见 [[03-可靠性问题-元素定位与时序]]。

## 5. 面试问答

**Q：浏览器自动化用 DOM 还是视觉？**

**A**：DOM/可访问性树精确、文本 token 便宜，但页面结构或 class 改版就断；视觉通用（任何界面），但图像 token 贵，而且分辨率/滚动/缩放会漂移。所以不要二选一 —— 推荐混合：DOM 为主，selector 找不到或匹配到多个时回退视觉；纯视觉只留给 Canvas、桌面软件等无 DOM 的界面。判断框架就是「有没有稳定的语义树、是否多义匹配、页面改版频率」。

> **追问**：为什么 DOM 多义匹配要处理？
> **A**：因为点「第一个匹配」经常点错（同名按钮 / 隐藏元素）；必须先确认可见性、唯一性，消歧不了再走视觉或问人。

## 6. 关联卡片

- [[02-动作循环-截图动作观察]]
- [[03-可靠性问题-元素定位与时序]]
- [[01-代码执行沙箱的选择]]

## 待补 TODO

- [ ] 补视觉定位的「漂移」实测（分辨率 / 滚动 / 缩放）
- [ ] 补「可访问性树」在浏览器与桌面的一致性要点
