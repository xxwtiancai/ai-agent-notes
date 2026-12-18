# 11-推理服务与部署

> **定位**：模型怎么跑起来并提供 API：vLLM、SGLang、TensorRT-LLM、TGI（已维护模式）、llama.cpp、Ollama、MLC-LLM、Xinference、KServe、Ray Serve、Triton、LocalAI，以及自建 vs 云 API 的权衡。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-推理引擎全景-服务框架与运行时.md` ◆
- [x] `02-推理部署选型-自建API与本地.md` ★

## 一句话结论

自托管 GPU 的标准答案是 **vLLM**（生态最广、OpenAI 兼容）或 **SGLang**（高吞吐、前缀复用强，多轮/多 Agent 共享前缀多时更优）；离线批处理追求 NVIDIA 极限 → **TensorRT-LLM**；本地/边缘 → **llama.cpp / Ollama**；K8s 管理 → **KServe + vLLM**；**TGI 已进入维护模式（官方推荐迁移 vLLM/SGLang）**；自建前先算利用率盈亏平衡（D9）。

## 本赛道要能回答的三问

1. 谁在做：vLLM 社区（UC Berkeley 起源）、LMSYS（SGLang）、NVIDIA（TensorRT-LLM、Triton）、Hugging Face（TGI）、ggml-org（llama.cpp）、Ollama、Xorbits（Xinference）、Anyscale（Ray）、KServe/CNCF、MLC AI、LocalAI。
2. 各方案优势：vLLM 的模型覆盖与 OpenAI 兼容、SGLang 的 RadixAttention 前缀缓存与吞吐、TensorRT-LLM 的 NVIDIA 极限性能、llama.cpp 的 CPU/量化/本地、Ollama 的易用、KServe 的 K8s 弹性。
3. 怎么选：GPU 数量与型号 → 在线/离线 → 长前缀与多轮比例 → K8s 与否 → 是否要极致吞吐（TensorRT）→ 本地/边缘/离线 → 团队运维能力。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 状态/许可证截至 2026-12-18

## 关联

- 原理卡：D9 [[03-vLLM与吞吐优化]]、[[04-自建vsAPI的成本盈亏平衡]]、[[05-推理服务的并发与排队]]、[[02-量化对Agent效果的影响]]
