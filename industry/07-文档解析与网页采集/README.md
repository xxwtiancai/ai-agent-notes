# 07-文档解析与网页采集

> **定位**：RAG/Agent 的入口层 —— 把 PDF/Office/图片变成干净结构化文本（Docling、MinerU、Unstructured、Marker、MarkItDown），把网页变成 LLM 友好内容（Crawl4AI、Firecrawl、Jina Reader、Crawlee），以及商业 OCR 服务。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-文档与采集全景-解析与抓取.md` ◆
- [x] `02-文档解析选型-PDF到Markdown.md` ★

## 一句话结论

**PDF→Markdown 先用 Docling（MIT、本地、表格/布局稳）或 MinerU（中文/学术 PDF 强，注意附加条款）**，Office 多格式快速转换用 **MarkItDown**；网页采集用 **Crawl4AI**（Apache-2.0）或 **Firecrawl**（AGPL-3.0，注意自托管/托管条款）；**解析质量要按「表格准确率 + 阅读顺序 + 公式/OCR」抽样实测**，不要只看 star。

## 本赛道要能回答的三问

1. 谁在做：IBM Research（Docling）、上海 AI Lab OpenDataLab（MinerU）、Unstructured、Datalab（Marker）、Microsoft（MarkItDown）、Firecrawl、Jina AI、Apify（Crawlee）；商业 OCR：LlamaIndex（LlamaParse）、Microsoft（Azure Document Intelligence）、AWS（Textract）、Google（Document AI）。
2. 各方案优势：Docling 的布局/表格与 MIT 许可、MinerU 的中文/公式/OCR、Marker 的速度与标记格式、MarkItDown 的多格式极简、Crawl4AI 的无 key 自托管、Firecrawl 的托管省事。
3. 怎么选：文档类型（PDF/扫描/Office/图片）→ 语言（中文）→ 表格公式需求 → 能否上云 → 规模与成本；网页看反爬/合规/是否要浏览器渲染。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 项目状态/许可证截至 2026-12-18

## 关联

- 原理卡：入门 M06 [[02-文档解析与切分策略]]、[[01-RAG全链路与三种知识方案取舍]]
- 同层：[[01-向量与检索全景-数据库与框架]]、[[02-检索选型-向量库嵌入式与混合]]
