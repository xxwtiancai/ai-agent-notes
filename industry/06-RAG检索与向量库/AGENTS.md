# 06-RAG 检索与向量库 · 子域 AGENTS

> 遵循 `../AGENTS.md`；下面是本赛道**专有**约束。

## 硬约束

1. **区分三类**：向量数据库（存向量+payload，可持久化/扩展）、搜索库（BM25/混合检索）、RAG 框架/图 RAG（Haystack、RAGFlow、LightRAG、GraphRAG）——不要并列成「向量库」一张表。
2. **许可证必须准确**：Elasticsearch 为三许可（AGPL-3.0 / SSPL / Elastic License 2.0）且已非 OSI 开源；OpenSearch 是 AWS 的 Apache-2.0 fork；Typesense 是 GPL-3.0；Weaviate 是 BSD-3-Clause + Weaviate License 双许可；Meilisearch 含企业版条款；pgvector 是 PostgreSQL License。
3. **区分库与数据库**：FAISS 是算法库（无持久化/运维/过滤服务）；Chroma 有嵌入与服务两种模式；LanceDB 是嵌入式/对象存储格式。
4. **不写「某库性能第一」**：向量库性能强依赖索引类型（HNSW/IVF/DiskANN）、过滤方式（pre/post-filter）、维度、内存；只写适用规模与约束，数字标「厂商宣称/第三方评测」。
5. **必须写嵌入模型锁定**：换 embedding 模型需重嵌入与重建索引，写清迁移策略（双写/新旧索引并行）。
6. **必须写评测**：recall@k、MRR、上下文精度，以及 chunking 的贡献；不要只比存储引擎。
7. **代码**：决策函数覆盖「小语料 / 已有 Postgres / 混合检索 / 嵌入式 / 大规模」输出。
