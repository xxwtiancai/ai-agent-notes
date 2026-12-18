# 01-沙箱与代码执行 · 子域 AGENTS

> 遵循 `../AGENTS.md`；下面是本赛道**专有**红线与写法约束。

## 硬约束

1. **术语不能错**：
   - 容器（namespace + cgroup）**不是**安全边界，共享宿主内核；
   - gVisor **不是 VM**，是用户态内核（Sentry）拦截 syscall，隔离强于容器、弱于 microVM；
   - microVM（Firecracker/Cloud Hypervisor）≠ 传统 VM（QEMU 全系统），它裁剪设备模型换取启动速度与内存开销；
   - WASM/WASI 是语言级沙箱，无通用系统调用，不替代 OS 隔离。
2. **不写逃逸利用**：只写「逃逸面 / 风险类别 / 防线」，禁止给可复现的逃逸步骤或 payload（占位符 `[PAYLOAD_PLACEHOLDER]`）。
3. **开源 SDK ≠ 开源平台**：Cloudflare Sandbox SDK（Apache-2.0）、Vercel Sandbox SDK（Apache-2.0）、Modal client（Apache-2.0）都只是客户端/接口，**托管平台本身闭源**，必须分开标注「许可 / 部署形态 / 是否可自托管」。
4. **冷启动数字必须有口径**：区分「API 返回沙箱对象」「执行第一条命令」「带依赖冷启动」，标注「厂商宣称 / 第三方实测（来源、日期）」；不得只给一个数字。
5. **必须写状态与许可证风险**：Daytona 2026-06 核心转私有、原仓库归档；Cloud Hypervisor 双许可；bubblewrap 是 LGPL-2.1+；Claude Code 为商业许可。
6. **必须写锁定与合规**：云厂商绑定（AWS/Azure/Cloudflare/Vercel）、数据出境、BYOC 是否支持。
7. **代码**：只用标准库；决策函数覆盖「不可信代码 / 可信脚本 / GPU / 必须自托管 / 无运维」几种输入。
