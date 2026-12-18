# 01-沙箱与代码执行

> **定位**：给模型/用户生成的代码找一个「敢跑」的执行环境 —— 谁在做、隔离路线怎么分、不同公司各自强在哪、怎么选。
> 所属层：[industry 行业生态与选型](../README.md) · **卡片清单以本文件为准**

## 卡片清单

- [x] `01-沙箱生态全景-公司与开源项目.md` ◆
- [x] `02-沙箱选型-隔离路线对比与判据.md` ★

## 一句话结论

隔离强度排序：**microVM（Firecracker/Kata/Cloud Hypervisor）> gVisor 用户态内核 > 容器（runc）> 进程/WASM（bubblewrap/nsjail/Wasmtime）**；平台分三派：开源自建（E2B/OpenSandbox/sandbox-runtime）、云厂商绑定（Cloudflare/Vercel/AWS/Azure）、封闭托管（Modal/Fly）。**不可信代码默认 microVM 起步**。

## 本赛道要能回答的三问

1. 沙箱领域谁是玩家：隔离原语（AWS/Google/OpenInfra/字节码联盟）+ 平台（E2B/Daytona/Modal/Cloudflare/Vercel）+ 编码 Agent 内置沙箱。
2. 各方案优势：Firecracker（快 + 独立内核）、gVisor（无需 KVM + 兼容容器）、Kata（OCI 兼容 + 强隔离）、E2B（开源自托管）、Modal（GPU）、Cloudflare（边缘 Workers）。
3. 怎么选：看**代码来源（谁写的）**、**后果（只读/写库/基建）**、**是否需要 GPU**、**能否上公有云**、**团队运维能力**。

## 完成标准

- [ ] 2 张卡通过 `../AGENTS.md` §6 的 DoD
- [ ] 卡片内代码可独立运行（含 assert）
- [ ] 所有项目状态/许可证标注「截至 2026-12-18（GitHub API）」

## 关联

- 原理卡：D6 [[02-隔离级别选择-进程容器VM]]、[[01-沙箱要防什么]]、[[03-能力边界与逃逸面]]
- 落地卡：D2 [[05-权限与沙箱执行]]、D7 [[01-代码执行沙箱的选择]]、D10 [[01-编码Agent的难点-长任务一致性]]
