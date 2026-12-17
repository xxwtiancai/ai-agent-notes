# 统一 LLM API 设计

> **一句话结论**：抽象层要统一**五个面**：消息模型、工具调用、流式、错误、参数；再加一个**能力查询**（这个模型支不支持工具/多模态）；抽象层只做**翻译与适配**，不做业务判断。

- **深度**：★★★
- **所属**：[[D2-Harness工程]] / 07-模型接入抽象
- **依赖**：[[04-扩展的权限边界]]
- **后续**：[[02-流式与工具调用差异的抹平]]

---

## 0. 这个问题在问什么

「多模型怎么统一接入」—— 换模型不改业务代码。

## 1. 核心框架

```
五个抽象面 + 能力查询

  ① 消息模型   统一 role/content（文本、图片、tool_call）
  ② 工具调用   统一「工具定义 → 调用意图 → 结果」
  ③ 流式       统一增量事件（text delta / tool delta / done）
  ④ 错误       统一类型（限流/超时/内容过滤/参数错）
  ⑤ 参数       temperature/max_tokens 等（能映射就映射）
  ⑥ 能力查询   该模型是否支持 tools / 多模态 / strict schema

例：Pi 的 pi-ai 统一 LLM API 就是这一层（见本地笔记）
```

## 2. 最小模板

```python
class Provider:
    """统一接口：chat(messages, tools) → {text, calls}"""
    def capabilities(self) -> dict: return {"tools": True, "vision": False}
    def chat(self, messages, tools=None): raise NotImplementedError

class A(Provider):
    def chat(self, messages, tools=None):
        return {"text": None, "calls": [{"name": "calc", "args": {"expr": "1+1"}}]}

class B(Provider):
    def chat(self, messages, tools=None):
        return {"text": None, "calls": [{"name": "calc", "args": {"expr": "1+1"}}]}

print(A().chat([]) == B().chat([]))
assert A().chat([]) == B().chat([])
```

## 3. 变体与权衡

| 抽象程度 | 适用 | 代价 | 何时不用 |
|---|---|---|---|
| 直连 SDK | 单模型 | 换模型要改 | — |
| 薄适配层 | 2–3 模型 | 要写适配 | — |
| 统一抽象层 | 多模型 | 抽象成本 | 单模型 |

**选择判据**：**会换模型就抽象；只用一个别过度设计。**

## 4. 坑与边界

- ⚠️ **假设模型能力一致** —— 工具/多模态支持不同。
- ⚠️ **抽象层做业务判断** —— 职责不清。
- ⚠️ **丢掉原始错误** —— 排障困难。

## 5. 面试问答

**Q：统一 LLM API 怎么设计？**

**A**：统一五个面（消息、工具调用、流式、错误、参数）+ 能力查询（支不支持 tools/多模态）；抽象层只做翻译适配，保留原始错误便于排障。参考 Pi 的 pi-ai。

> **追问**：模型差异怎么处理？
> **答**：归一化成内部结构；不支持的降级（如工具调用退文本解析），并靠能力查询决定走哪条路。

## 6. 关联卡片

- [[02-流式与工具调用差异的抹平]]
- 深潜：[[D7-工具与协议生态]]（FC 差异）
- 本地资产：`../learning-docs/pi/03-pi-ai统一LLM-API.md`

## 待补 TODO

- [ ] 补 pi-ai 的设计要点
- [ ] 补各家差异对照（标版本）
