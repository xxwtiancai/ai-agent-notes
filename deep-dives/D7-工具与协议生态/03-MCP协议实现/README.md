# 03-MCP协议实现

> **定位**：MCP 的三种原语（tools / resources / prompts）、传输、Server / Client 实现、鉴权与安全、2026 规范变化。
> 所属分支：[[D7-工具与协议生态]] · **卡片清单以本文件为准**（分支 README 的知识地图仅为概览）

---

## 卡片清单

- [x] `01-三种原语-tools-resources-prompts.md` ★★★
- [x] `02-传输方式-stdio-SSE-StreamableHTTP.md` ★★★
- [x] `03-写一个MCP-Server.md` ★★★
- [x] `04-写一个MCP-Client.md` ★★
- [x] `05-MCP与FC的正交关系.md` ★★★
- [x] `06-MCP鉴权与OAuth对齐.md` ★★
- [x] `07-MCP安全性设计.md` ★★
- [x] `08-2026规范新特性-无状态核心Tasks-MCPApps.md` ◆
- [x] `09-MCP是否过时-热度下降的判断.md` ◆
- [x] `10-平台侧统一管理MCP.md` ★★

## 完成标准

- [x] 卡片清单齐全、文件均存在，结构完整（0–6 节 + 非空 TODO）
- [x] 所有数字与结论标注来源/日期，不确定项写「待核实」
- [ ] 本子域相关实验在 `../code/` 里可运行
- [ ] 能不看卡片回答本子域对应的面试题（见分支 README 第 6 节映射表）

## 本子域专属的坑

> 约束见 [AGENTS.md](AGENTS.md)（本子域独有）与 [../AGENTS.md](../AGENTS.md)（分支级）。
> 这里只记写作过程中发现的、AGENTS.md 里还没写的坑。

- MCP 规范引用不标版本/日期；把 MCP 与 FC 混为一谈；只写最小 server 不讲鉴权、网关与信任边界。

## 关联

- 上级：[[D7-工具与协议生态]]
- 协作子域：[[01-Function-Calling底层]]、[[06-A2A与Agent间协议]]、[[05-大规模工具集治理]]
