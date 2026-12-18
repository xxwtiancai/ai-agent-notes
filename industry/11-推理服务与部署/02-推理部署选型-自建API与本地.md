# 推理部署选型-自建API与本地

> **一句话结论**：先算**该不该自建**（长期高利用率 + 数据私有化 + 模型稳定才划算），再选引擎：自建 GPU 默认 **vLLM**，长前缀/多轮共享多且追求吞吐 → **SGLang**，NVIDIA 离线批处理极限 → **TensorRT-LLM**；K8s 弹性 → **KServe + vLLM**；本地/边缘 → **llama.cpp / Ollama**。**TGI 不要新用**，量化必须回归 Agent 任务。

- **深度**：★
- **所属**：industry / 11-推理服务与部署
- **依赖**：[[01-推理引擎全景-服务框架与运行时]]、[[04-自建vsAPI的成本盈亏平衡]]
- **后续**：[[05-推理服务的并发与排队]]

---

## 0. 这个问题在问什么

「我们要私有化部署模型，用什么引擎？需要几张卡？比调 API 便宜吗？」—— 要能给出**从成本判断到引擎选型再到容量与验收**的完整链路；面试官会追问利用率、量化、并发与 p95。

## 1. 核心框架

```
推理部署选型漏斗

① 必须自建吗？  数据不能出域 / 长期高利用率 / 模型自托管且调用量大 → 自建
                否则云 API 起步（先算：自建成本 = GPU 折旧/租用 + 运维人力 + 利用率损失）
      ↓
② 部署形态？    本地/边缘 → llama.cpp / Ollama
                K8s 集群 → KServe(+vLLM) / Xinference
                裸 GPU / 少量卡 → vLLM 直接部署
      ↓
③ 负载特征？    多轮/多 Agent 共享长前缀 → SGLang（RadixAttention）
                通用在线 API → vLLM（OpenAI 兼容）
                NVIDIA 离线批处理极限 → TensorRT-LLM
      ↓
④ 验收指标      TTFT p95 · TPOT/tokens/s · 并发饱和点 · 单百万 token 成本 · GPU 利用率
                量化后：tool calling / JSON / 长上下文回归
```

**自建 vs 云 API 判断表**

| 维度 | 倾向自建 | 倾向云 API |
|---|---|---|
| 数据合规 | 必须私有化/离线 | 可接受出域、已签 DPA |
| 调用量 | 长期稳定、GPU 利用率能拉高 | 波动大、量小、试用期 |
| 模型 | 开源可自托管且版本稳定 | 最前沿闭源模型、频繁换代 |
| 团队 | 有 GPU/推理运维经验 | 无 GPU 运维、缺 MLOps |
| 成本 | 折旧+运维+利用率 < API 账单 | API 按量、无闲置成本 |

**引擎选型矩阵**

| 需求 | vLLM | SGLang | TensorRT-LLM | llama.cpp | Ollama |
|---|---|---|---|---|---|
| 模型覆盖 | **最广** | 广 | NVIDIA 优化模型为主 | GGUF 生态 | 拉取即用 |
| 多轮/共享前缀 | 好 | **最强** | 好 | 一般 | 一般 |
| OpenAI 兼容 | ✅ | ✅ | 需封装 | llama-server | ✅ |
| 结构化输出 | ✅ | ✅（强） | 需配置 | 有限 | 有限 |
| 本地/CPU | ✗ | ✗ | ✗ | **强** | 易用 |
| 运维复杂度 | 中 | 中 | 高 | 低 | 最低 |
| 许可 | Apache-2.0 | Apache-2.0 | NVIDIA 条款 | MIT | MIT |

## 2. 最小模板

```python
def choose_serving(*, where: str = "self_gpu", gpus: int = 0, vendor: str = "nvidia",
                   shared_prefix: bool = False, offline_batch: bool = False) -> str:
    """
    where: cloud_api | self_gpu | k8s | laptop | edge
    """
    if where == "cloud_api":
        return "云 API 优先（低于盈亏平衡阈值不要自建；见 D9 自建 vs API 卡）"
    if where in ("laptop", "edge"):
        return "ollama（开发体验/快速试用）或 llama.cpp（嵌入式/离线/极致控制）"
    if where == "k8s":
        return "kserve + vllm runtime（弹性、缩容到 0）；多模型/embedding/rerank 平台可选 xinference"
    if vendor == "nvidia" and offline_batch:
        return "tensorrt-llm（NVIDIA 离线批处理极限吞吐）；否则 vllm/sglang 批处理更省心"
    if shared_prefix or gpus >= 8:
        return "vllm 或 sglang（同负载压测后定；长前缀/多轮共享多倾向 sglang）"
    return "vllm（单机/少卡，OpenAI 兼容，生态最全）"


assert choose_serving(where="cloud_api").startswith("云 API")
assert choose_serving(where="laptop").startswith("ollama")
assert choose_serving(where="k8s").startswith("kserve")
assert choose_serving(offline_batch=True, vendor="nvidia").startswith("tensorrt-llm")
assert choose_serving(offline_batch=True, vendor="amd").startswith("vllm")
assert choose_serving(shared_prefix=True).startswith("vllm 或 sglang")
assert choose_serving(gpus=1, shared_prefix=False).startswith("vllm")
print("8 卡、多轮共享前缀 →", choose_serving(gpus=8, shared_prefix=True))
```

## 3. 变体与权衡

| 组合 | 适用 | 优点 | 代价 | 何时不用 |
|---|---|---|---|---|
| vLLM 自建单机/多卡 | 私有化、通用在线服务 | 生态全、OpenAI 兼容、特性齐 | 调优/显存管理要经验 | NVIDIA 离线极致吞吐 |
| SGLang + prefix cache | 多轮对话、Agent 共享长系统提示、RAG 重复上下文 | 前缀复用省算力、吞吐高 | 适配面略窄、配置项多 | 短单轮问答为主 |
| TensorRT-LLM | NVIDIA 批量离线、模型固定 | 极致延迟/吞吐 | 编译与版本成本、硬件锁定 | 模型常换、AMD 卡 |
| KServe/Ray Serve | 多模型、自动扩缩容、K8s 标准 | 弹性、灰度、统一网关 | 集群与运维复杂 | 单机小流量 |
| llama.cpp/Ollama | 本地开发、边缘、离线 | 便宜、隐私、易用 | 吞吐低、并发弱 | 在线多租户 |
| 云 API | 量小、闭源模型、无 GPU 团队 | 零运维、最新模型 | 出域、长期贵、限流 | 强私有化/规模稳定 |

## 4. 坑与边界

- **不算利用率就自建**：GPU 闲置 70% 的自建一定比 API 贵；先按 D9 的盈亏平衡与实测吞吐算。
- **量化影响 Agent**：4bit/8bit 对 JSON 输出、工具调用和长上下文的影响要单独回归；别只测 perplexity。
- **吞吐口径**：TTFT、TPOT、tokens/s 受输入/输出长度、并发、prefix 命中影响；benchmark 必须同配置。
- **容量与排队**：并发升高后排队延迟非线性上升；做限流/排队/超时与降级（回 D9 并发卡）。
- **许可**：TensorRT-LLM 含 NVIDIA 条款；模型权重许可是单独一层（Llama 许可等）；TGI 归档/维护模式。
- **可观测**：没有 TTFT/利用率/队列指标无法定位性能与成本问题。

## 5. 面试问答

**Q1：私有化部署 70B 模型，vLLM 还是 SGLang，要几张卡？**
A：先用目标模型与量化精度实测单卡吞吐（输入/输出长度按业务分布），按峰值并发算所需副本数与卡数，再加 20–30% 冗余；引擎先 vLLM（兼容与生态），若多轮共享长前缀显著再压测 SGLang。需要张量并行时注意卡间互联。
- 追问：精度怎么选？→ 先跑 FP8/INT8 基线与 4bit 对照，测任务成功率、工具调用合法率与长上下文表现，再按成本选。

**Q2：自建和 API 怎么算账？**
A：自建年成本 = 卡租用/折旧 + 机房/电力 + 人力（约 0.5–1 人）+ 低利用率浪费；API 成本 = 输入/输出 token 单价 × 用量（含缓存折扣）。把真实日请求量与 token 分布代入，算盈亏平衡利用率；量小或波动大通常 API 胜。
- 追问：自建还有哪些隐性收益/成本？→ 收益：数据不出域、可微调、延迟可控；成本：模型升级、推理框架升级、故障值班、GPU 供给风险。

**Q3：本地 Ollama 演示效果很好，能直接上线吗？**
A：开发与单用户可以；生产要考虑并发调度、多租户隔离、监控告警、量化选项、模型热更新与限流。线上用 vLLM/SGLang + K8s/KServe；Ollama 只保留给开发或边缘单机。

## 6. 关联卡片

- 原理：[[04-自建vsAPI的成本盈亏平衡]]、[[05-推理服务的并发与排队]]、[[02-量化对Agent效果的影响]]、[[03-vLLM与吞吐优化]]
- 同层：[[01-推理引擎全景-服务框架与运行时]]、[[02-AI网关选型-统一API与成本]]
- 落地：[[01-本地模型与Ollama]]

## 待补 TODO

- [ ] 补 70B/32B 模型在单卡/多卡上的吞吐-并发压测表
- [ ] 补 KServe + vLLM 最小部署清单（GPU 调度、探针、扩缩容阈值）
- [ ] 补量化前后 Agent 任务回归结果（JSON/工具/长上下文）
