# 文档解析选型-PDF到Markdown

> **一句话结论**：别按 star 选解析器，按**文档类型与约束**选：Office/多格式速转 → **MarkItDown**；中文/学术/表格公式 PDF → **MinerU** 或 **Docling**（双跑抽样对比）；纯本地 MIT 优先 → **Docling**；扫描件可上云 → **LlamaParse / Azure DI**；网页采集自托管 → **Crawl4AI**，要省事 → **Firecrawl**（注意 AGPL）。**解析器是入口，评测要测到下游回答正确率。**

- **深度**：★
- **所属**：industry / 07-文档解析与网页采集
- **依赖**：[[01-文档与采集全景-解析与抓取]]、[[02-文档解析与切分策略]]
- **后续**：[[04-混合检索与Rerank]]

---

## 0. 这个问题在问什么

「我们的 PDF 知识库该用哪个解析器？要不要买 OCR？网页采集怎么合规？」—— 需要给出一条从文档特征到工具、到**质量验收指标**的链路，并说清许可证与数据合规风险。

## 1. 核心框架

```
解析/采集选型漏斗

① 来源是什么？
   ├─ 网页/站点 → ② 自托管(Crawl4AI/Crawlee) 还是托管(Firecrawl/Jina Reader)？检查 robots/ToS
   └─ 文件 → ② 类型？ Office/HTML/音频 → MarkItDown
                       PDF → ③ 有没有文本层？扫描件要不要 OCR？
                              ├─ 要 OCR：可上云 → LlamaParse/Azure DI；离线 → MinerU/Docling+本地 OCR
                              └─ 有文本层：④ 中文学术/复杂表格？ → MinerU / Docling 双跑
                                            普通文档 → Docling（MIT、本地）
      ↓
⑤ 质量验收（20 份业务文档）：表格单元格准确率 · 阅读顺序 · 公式/代码保真 · OCR 错字率 · 页均耗时 · 下游问答正确率
```

**场景 → 推荐工具**

| 场景 | 首选 | 备选 | 不推荐 |
|---|---|---|---|
| Office/HTML/多格式快转 | MarkItDown | Unstructured | 只支持 PDF 的解析器 |
| 中文/学术 PDF（公式、表格） | MinerU | Docling、Marker | MarkItDown（版面弱） |
| 合同/财报（表格+版式，要 MIT） | Docling | Marker | 直接丢多模态模型（贵/不可复现） |
| 扫描件/低质影印，可上云 | LlamaParse、Azure DI | AWS Textract、Google DI | 纯文本解析器（输出空） |
| 扫描件，必须离线 | MinerU（含 OCR）或 Docling + 本地 OCR | PaddleOCR 组合 | 云 API（合规不允许） |
| 动态网页/全站，自托管 | Crawl4AI | Crawlee（Node 深度定制） | 手写 requests（渲染缺失） |
| 临时抓几个页面 | Jina Reader | Crawl4AI | 上重型爬虫框架 |
| 全站爬取 + 搜索 + 结构化，能付费 | Firecrawl（AGPL） | Crawl4AI 自建 | 忽略 AGPL 与数据出域 |

## 2. 最小模板

```python
def choose_doc_pipeline(*, web: bool = False, pdf: bool = True, chinese: bool = False,
                        complex_layout: bool = False, need_offline: bool = True,
                        scanned: bool = False, self_host_web: bool = True) -> str:
    if web:
        if not self_host_web:
            return "firecrawl / jina-reader（托管 API，先确认合规与数据出域）"
        return "crawl4ai（自托管；需要复杂浏览器自动化/代理池时用 crawlee）"
    if not pdf:
        return "markitdown（Office/多格式快速转 Markdown）"
    if scanned:
        if not need_offline:
            return "LlamaParse / Azure Document Intelligence（云 OCR 兜底）"
        return "MinerU（自带 OCR）或 Docling + 本地 OCR"
    if chinese or complex_layout:
        return "MinerU 或 Docling 双跑，用业务文档抽样对比表格与阅读顺序"
    if need_offline:
        return "docling（MIT、本地可跑）"
    return "docling 优先；复杂版式再用 LlamaParse 兜底"


assert choose_doc_pipeline(web=True, self_host_web=True).startswith("crawl4ai")
assert choose_doc_pipeline(web=True, self_host_web=False).startswith("firecrawl")
assert choose_doc_pipeline(pdf=False).startswith("markitdown")
assert choose_doc_pipeline(scanned=True, need_offline=False).startswith("LlamaParse")
assert choose_doc_pipeline(scanned=True, need_offline=True).startswith("MinerU")
assert choose_doc_pipeline(chinese=True).startswith("MinerU 或 Docling")
assert choose_doc_pipeline(need_offline=True).startswith("docling")
print(choose_doc_pipeline(web=False, chinese=True, complex_layout=True))
```

## 3. 变体与权衡

| 方案 | 优点 | 代价 | 何时不用 |
|---|---|---|---|
| MarkItDown 直转 | 零配置、多格式、快 | 表格/版式弱、无 OCR | 合同/财报/学术 PDF |
| Docling 本地 | MIT、本地、表格/版面好、可接自研管线 | 模型依赖、速度一般 | 只要纯文本抽取的简单文档 |
| MinerU 本地 | 中文/公式/OCR 强、Markdown 干净 | 附加条款、资源重、迭代快 | 英文简单文档、资源受限环境 |
| Marker 批量 | 快、输出干净、可批量 | 许可与云边界核对；复杂版式仍需测 | 有强表格/中文需求的场景 |
| 云 OCR（LlamaParse/Azure DI 等） | 扫描件准确率稳、省人力 | 按页计费、数据出域、厂商绑定 | 合规禁止上传的文档 |
| Crawl4AI 自托管 | Apache-2.0、可定制、无 key | 反爬/渲染/代理自己维护 | 只有少量页面 → Jina Reader |
| Firecrawl 托管/自托管 | 全站爬取、搜索、结构化开箱 | AGPL（自托管）、计费、数据出域 | 要私有化又不想开源修改 |

## 4. 坑与边界

- **只测 demo 不测业务**：演示 PDF 都干净；真实文档有双栏、页眉页脚、合并单元格、扫描倾斜。必须用 20 份业务文档抽样。
- **解析质量的验收指标**：表格单元格准确率、阅读顺序正确率、公式/代码块保真率、扫描件字符错误率、页均耗时/成本；再测下游（回答正确率、引用命中率）。
- **切块在解析之后**：解析输出的结构（标题层级、表格）要保留给切块用，别先拍平再切（见 [[02-文档解析与切分策略]]）。
- **网页采集合规**：遵守 robots 与 ToS、不绕过验证码/登录墙/付费墙、尊重版权、个人信息最小化；采集内容进入记忆/知识库时按不可信来源隔离（D6）。
- **许可证**：Firecrawl AGPL-3.0；MinerU 附加条款；云服务按页计费且数据出域。
- **成本**：PDF 解析 CPU/GPU 成本与 LLM 兜底成本要计入；大批量先算页数×单价。

## 5. 面试问答

**Q1：中文财报/论文 PDF 怎么做解析？**
A：先用 MinerU（中文、表格、公式、内置 OCR）或 Docling（MIT、版面稳）做本地解析输出 Markdown/JSON；拿 10–20 份真实文档人工核对表格与公式，不达标再对个别页面用多模态模型/云 OCR 兜底。不会直接整篇丢给大模型。
- 追问：为什么不用云 OCR 一条龙？→ 数据合规、按页计费、批量成本、不可复现；除非是扫描件且允许上云，本地解析优先。

**Q2：网页数据采集怎么选、怎么避免踩法务雷？**
A：量小用 Jina Reader；要自托管和定制用 Crawl4AI（Apache-2.0）；全站爬取与结构化且接受费用/托管用 Firecrawl（注意 AGPL 与数据出域）。采集前看 robots 与 ToS，不绕验证码/登录墙，个人信息做最小化与删除机制。
- 追问：Firecrawl 自托管会触发什么？→ AGPL-3.0：若修改并通过网络向他人提供服务，需要提供对应修改源码；内部使用也要走法务确认。

**Q3：解析器换了以后怎么证明没变差？**
A：维护一份解析回归集（20 份文档 + 期望关键字段/表格片段），换工具就跑同一评测；指标包括表格准确率、顺序、保真与下游问答分数。没有回归集就会「换了感觉好些」但实际退化。
- 追问：解析和切块哪个优先优化？→ 先保证解析不丢结构，再调切块；两者都会显著影响召回，用端到端评测判断。

## 6. 关联卡片

- 原理：[[02-文档解析与切分策略]]、[[04-混合检索与Rerank]]、[[08-失效排查路径-四层定位]]
- 同层：[[01-文档与采集全景-解析与抓取]]、[[02-检索选型-向量库嵌入式与混合]]
- 落地：[[07-分层评测-召回率精确率Faithfulness]]

## 待补 TODO

- [ ] 补「解析质量回归集」模板与评分脚本
- [ ] 补 MinerU / Docling / Marker 在 20 份真实 PDF 上的对比数据
- [ ] 补扫描件离线 OCR 的推荐组合与许可核对
