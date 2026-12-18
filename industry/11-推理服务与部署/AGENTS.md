# 11-推理服务与部署 · 子域 AGENTS

> 遵循 `../AGENTS.md`；下面是本赛道**专有**约束。

## 硬约束

1. **区分推理引擎与服务平台**：vLLM/SGLang/TGI/TensorRT-LLM/llama.cpp 是引擎；Ollama/Xinference/KServe/Ray Serve/Triton/LocalAI 是运行/服务平台（有的内置引擎）。不要全叫「推理框架」。
2. **许可证精确**：vLLM / SGLang / TGI / MLC-LLM / Xinference / Ray / KServe 为 Apache-2.0；llama.cpp / Ollama / LocalAI 为 MIT；Triton 为 BSD-3-Clause；TensorRT-LLM 许可证含 NVIDIA 条款（NEEDS review）；模型权重许可是另一层（如 Llama 许可）。
3. **状态必须写**：TGI 已进入维护模式/归档，README 明确推荐 vLLM、SGLang、llama.cpp、MLX；不要把它列为新项目首选。
4. **性能数字必须有口径**：吞吐（tokens/s）、TTFT、TPOT、并发数、输入/输出长度、量化、GPU 型号、是否开启 prefix cache；不得只写「快 N 倍」。
5. **必须写量化对 Agent 任务的影响**：困惑度下降 ≠ Agent 任务可用；function calling/JSON/长上下文要单独回归（回链 D9 量化卡）。
6. **代码**：决策函数覆盖「云 API / 本地 / 边缘 / 在线高并发 / 离线批处理 / K8s」输出。
