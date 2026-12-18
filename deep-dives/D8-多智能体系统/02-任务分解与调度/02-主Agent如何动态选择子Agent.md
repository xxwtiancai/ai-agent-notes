# 主Agent如何动态选择子Agent

> **一句话结论**：主 Agent 选子 Agent 靠**能力匹配 + 历史表现 + 成本** 三维打分，**路由失败要有处理**：重路由 / 降级 / 升级人工；**选完之后还要能换**（子 Agent 失败或表现差要能重派）。

- **深度**：★★★
- **所属**：[[D8-多智能体系统]] / 02-任务分解与调度
- **依赖**：[[01-任务分解的粒度]]
- **后续**：[[03-固定工作流vs动态判断]]、[[06-子任务失败可回退与进度可观测]]

---

## 0. 这个问题在问什么

「主 Agent 怎么知道该派给谁？」—— 面经 7.4；核心是**选择机制 + 失败处理**。

## 1. 核心框架

```
选择三维打分

  ① 能力匹配   子 Agent 的 description / skills 是否覆盖任务
  ② 历史表现   过去同类任务的成功率（有数据可用）
  ③ 成本       模型大小 / 预估 token / 延迟

  路由失败三件事（必讲）
    无匹配      → 降级到通用 Agent / 用工具 / 上报人工
    选错 Agent  → 执行失败或结果不符 → 重路由 / 换 Agent
    路由不稳    → 固定「兜底 Agent」+ 记录路由日志供复盘
```

**选择信号表**

| 信号 | 来源 | 权重 | 注意 |
|---|---|---|---|
| 能力描述匹配 | Agent Card / skills 描述 | 高 | 描述要写清「不用于」 |
| 历史成功率 | 执行统计 | 高（有数据时） | 冷启动时用默认 |
| 当前负载 | 调度器 | 中 | 防派给忙的 |
| 成本 | 模型 / 预估 token | 中 | 别为省小钱派错人 |
| 专精度 | 专家 vs 通才 | 中 | 专家不是万能 |

## 2. 最小模板

```python
def pick_agent(task: dict, agents: list[dict]) -> dict:
    scored = []
    for a in agents:
        if task["kind"] not in a["skills"]:
            continue
        score = (a.get("reliability", 0.5) * 0.5
                 - a.get("load", 0) * 0.1
                 - a.get("cost", 1) * 0.05)
        scored.append((score, a["name"]))
    if not scored:
        return {"agent": None, "fallback": "no_capable_agent"}     # 路由失败
    scored.sort(reverse=True)
    return {"agent": scored[0][1], "fallback": None}

agents = [
    {"name": "query-a", "skills": ["查单"], "reliability": 0.9, "load": 3, "cost": 1},
    {"name": "query-b", "skills": ["查单"], "reliability": 0.8, "load": 0, "cost": 1},
]
r = pick_agent({"kind": "查单"}, agents)
assert r["agent"] in {"query-a", "query-b"} and r["fallback"] is None
assert pick_agent({"kind": "改密"}, agents)["fallback"] == "no_capable_agent"

def on_failure(failed_agent: str, tried: set, agents: list[dict], kind: str) -> str:
    cands = [a["name"] for a in agents if kind in a["skills"] and a["name"] not in tried]
    return cands[0] if cands else "escalate_human"

assert on_failure("query-a", {"query-a"}, agents, "查单") == "query-b"
assert on_failure("query-b", {"query-a", "query-b"}, agents, "查单") == "escalate_human"
print(r)
```

## 3. 变体与权衡

| 方式 | 质量 | 成本 | 何时用 |
|---|---|---|---|
| 规则路由（任务类型 → 固定 Agent） | 中 | 低 | 类型少且稳定 |
| 描述匹配（模型选） | 中高 | 中 | 类型多变 |
| 历史表现加权 | 高 | 中（要有统计） | 有数据后 |
| 全量广播（人人都试） | 质量高但重复 | 最高 | 有争议 / 质量优先 |

**选择判据**：**冷启动用描述匹配 + 固定兜底；有数据后加历史表现。**

## 4. 坑与边界

- ⚠️ **无路由失败处理** —— 施工图常见错误；无匹配 / 选错 / 不稳都要有兜底。
- ⚠️ **只看能力不看负载** —— 把活全派给一个 Agent 形成瓶颈。
- ⚠️ **描述不写「不用于」** —— 选错概率高（与 D7 · 02 的 ACI 一致）。
- ⚠️ **选完就不能换** —— 失败要能重路由 / 升级。
- **边界**：固定 vs 动态的权衡见 [[03-固定工作流vs动态判断]]；调度拓扑见 [[04-中心化vs去中心化调度]]。

## 5. 面试问答

**Q：主 Agent 怎么动态选择子 Agent？选错了怎么办？**

**A**：三维打分：能力匹配（description / skills 是否覆盖）、历史表现（同类任务成功率）、成本（模型与预估 token），再看负载。描述里的「不用于」很重要 —— 不然容易选错。路由失败有三种处理：无匹配 → 降级到通用 Agent 或工具，再不行上报人工；选错 → 执行失败后重路由换一个，排除已试过的；不稳定 → 设固定兜底 Agent，并把路由决策记日志供复盘。

> **追问**：路由历史表现从哪来？
> **A**：从执行统计来 —— 每次任务记录「谁执行、成功没成功、耗时、成本」，按任务类型聚合成功率；没有数据时用默认分与描述匹配，有了数据再加权。

## 6. 关联卡片

- [[01-任务分解的粒度]]
- [[03-固定工作流vs动态判断]]
- [[06-子任务失败可回退与进度可观测]]

## 待补 TODO

- [ ] 补「路由日志」字段（与 D4 对齐）
- [ ] 补冷启动时的默认评分策略
