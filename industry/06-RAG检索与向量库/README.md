# 06-RAG 检索与向量库

> **定位**：检索层有哪些数据库/引擎/框架（Milvus、Qdrant、Weaviate、Chroma、pgvector、LanceDB、Elasticsearch、OpenSearch、Vespa、FAISS，以及 RAGFlow/LightRAG/GraphRAG/Haystack），各自适合多大体量、什么许可、怎么选。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-向量与检索全景-数据库与框架.md` ◆
- [x] `02-检索选型-向量库嵌入式与混合.md` ★

## 一句话结论

**已有 Postgres 先用 pgvector**（带事务、运维成本最低）；要强过滤/独立扩展 → **Qdrant**；十亿级/水平扩展 → **Milvus**；嵌入式/本地 → **LanceDB / Chroma**；全文+向量混合 → **OpenSearch / Elasticsearch / Vespa**；小语料（<5k 块）先别上向量库。**chunking 与召回评测比选哪个库更决定效果**；嵌入模型维度会锁定索引，要预留重嵌入方案。

## 本赛道要能回答的三问

1. 谁在做：Zilliz（Milvus，LF AI & Data 托管）、Qdrant、Weaviate、Chroma、PostgreSQL 生态（pgvector）、LanceDB、Yahoo（Vespa）、Elastic（Elasticsearch）、AWS（OpenSearch）、Meta（FAISS）、Meilisearch、Typesense、InfiniFlow（RAGFlow）、deepset（Haystack）、港大（LightRAG）、微软（GraphRAG）。
2. 各方案优势：pgvector 的事务与 SQL 过滤、Qdrant 的过滤与量化、Milvus 的分布式规模、Chroma/LanceDB 的嵌入与本地体验、OpenSearch/ES 的混合检索、Vespa 的排序表达力。
3. 怎么选：语料规模 → 是否已有 Postgres → 是否需要混合检索 → 部署形态 → 许可证（Elastic 三许可、Typesense GPL、Weaviate 双许可）。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 项目状态/许可证截至 2026-12-18

## 关联

- 原理卡：D5 上下文工程、入门 M06 RAG 与知识接入、D1 [[03-长期记忆vsRAG-区别与架构差异]]
- 同层：[[01-文档与采集全景-解析与抓取]]、[[02-检索选型-向量库嵌入式与混合]]
