# 三种原语-tools-resources-prompts

> **一句话结论**：MCP 有三类原语，**控制方不同**：**tools 由模型决定调用**（model-controlled）、**resources 由应用决定提供**（application-controlled）、**prompts 由用户选用**（user-controlled）；搞混控制方是面试最高频错误。*（依据：MCP 规范 2025-06-18，访问日期 2026-12-18；以官方规范为准）*

- **深度**：★★★
- **所属**：[[D7-工具与协议生态]] / 03-MCP协议实现
- **依赖**：[[05-MCP与FC的正交关系]]
- **后续**：[[02-传输方式-stdio-SSE-StreamableHTTP]]、[[03-写一个MCP-Server]]

---

## 0. 这个问题在问什么

「MCP 的 tools / resources / prompts 分别是什么、谁决定用哪个？」—— 关键不是定义，是**控制方**。

## 1. 核心框架

```
三原语与控制方

  tools      model-controlled     模型说「我要调哪个」
             → 宿主/客户端暴露给模型，由模型发起调用
  resources  application-controlled  应用决定给模型看哪些（像"文件/文档"）
             → 客户端先列出/订阅，由应用选择内容塞进上下文
  prompts    user-controlled      用户主动选用的模板（斜杠命令 / 菜单）
             → 用户挑一个，展开成消息

  关系：同一台 Server 可以同时暴露三类；客户端按自己的能力选择支持哪些
```

**三原语对照表**

| 原语 | 语义 | 谁控制 | 典型用途 | 例子 |
|---|---|---|---|---|
| tools | 可执行的动作 | **模型** | 查数据 / 调 API / 写操作 | `search_orders`、`create_refund` |
| resources | 可读的上下文数据 | **应用** | 文件、文档、数据库 schema、日志 | `file:///notes/todo.md` |
| prompts | 可复用的提示模板 | **用户** | 常用任务模板、斜杠命令 | `summarize_doc(doc_id)` |

## 2. 最小模板

```python
# 用最小数据结构表达「控制方」语义（完整 Server 见 03 卡）
PRIMITIVES = {
    "tools":     {"controlled_by": "model",        "methods": ["tools/list", "tools/call"]},
    "resources": {"controlled_by": "application",  "methods": ["resources/list", "resources/read"]},
    "prompts":   {"controlled_by": "user",         "methods": ["prompts/list", "prompts/get"]},
}

def can_model_call(p: str) -> bool:
    return PRIMITIVES[p]["controlled_by"] == "model"

assert can_model_call("tools") is True
assert can_model_call("resources") is False
assert can_model_call("prompts") is False
assert PRIMITIVES["resources"]["controlled_by"] == "application"
print("primitives ok")
```

## 3. 变体与权衡

| 需求 | 该用 | 不该用 | 原因 |
|---|---|---|---|
| 模型自主选择动作 | tools | resources | resources 不主动触发 |
| 让模型读一份固定文档 | resources | tools | 不需要「调用」 |
| 提供可复用的工作流模板 | prompts | tools | 模板是用户选的，不是模型选的 |
| 敏感写操作 | tools + 权限（D6） | prompts | 模板不承担权限 |

**选择判据**：**谁该决定「用不用」？** 模型决定 → tools；应用决定 → resources；用户决定 → prompts。

## 4. 坑与边界

- ⚠️ **控制方搞错** —— 本子域核心禁止项；三种原语的控制方必须对应准。
- ⚠️ **不标规范版本** —— 所有 MCP 引用标版本与访问日期（2025-06-18 / 2026-12-18）。
- ⚠️ **把 resources 当 tools 用** —— 资源只能读、不能「执行」。
- ⚠️ **prompts 里塞权限** —— prompts 只是模板，不能做权限控制。
- **边界**：协议语义归本卡；运行时权限归 D6 · 03；传输见 [[02-传输方式-stdio-SSE-StreamableHTTP]]。

## 5. 面试问答

**Q：MCP 的三种原语是什么？有什么区别？**

**A**：tools、resources、prompts，核心区别是控制方。tools 是 model-controlled —— 暴露给模型，由模型决定调用（如 search_orders）；resources 是 application-controlled —— 由应用决定把哪些上下文（文件、文档、schema）提供给模型；prompts 是 user-controlled —— 用户主动选的模板，比如斜杠命令。三者可以同时出现在一个 Server 里，客户端按能力支持。参考 MCP 规范 2025-06-18。

> **追问**：为什么 resources 不能给模型自由调用？
> **A**：因为语义不同 —— resources 是「上下文数据」，暴露太多会撑爆上下文、且模型不应自主遍历系统资源；是否注入由应用控制更安全（也符合最小权限）。

## 6. 关联卡片

- [[02-传输方式-stdio-SSE-StreamableHTTP]]
- [[03-写一个MCP-Server]]
- [[05-MCP与FC的正交关系]]
- 入门版：[[05-MCP原理-三种原语与传输]]

## 待补 TODO

- [ ] 核对 2026 版规范是否新增/调整了原语（标版本）
- [ ] 补采样子集（sampling / roots / elicitation）与原语的区别
