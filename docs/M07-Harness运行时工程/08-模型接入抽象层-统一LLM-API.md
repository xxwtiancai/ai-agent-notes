# 模型接入抽象层：统一 LLM API

> **一句话结论**：Harness 要把「不同模型的接口差异」抹平成一套统一 API —— 消息格式、工具调用、流式、错误码；抽象层的价值是**换模型不改业务代码**。

- **深度**：★★
- **所属**：[[M07-Harness运行时工程]]
- **依赖**：[[06-权限与安全模型-最小权限沙箱审计]]
- **后续**：[[09-多前端与协议适配-TUI-IDE-HTTP]]

---

## 0. 这个问题在问什么

面试官问「模型怎么抽象」「换模型要改多少代码」。
真实工程里，模型 API 的差异（工具调用格式、流式事件、错误码、并发限制）都会漏到业务层 —— 抽象层就是挡这一层。

## 1. 核心框架

```
统一 LLM API 的五个抽象面

  ① 消息模型      统一 role / content（文本 / 图片 / tool_call）
  ② 工具调用      统一「工具定义 → 调用意图 → 结果」的结构
  ③ 流式          统一增量事件（text delta / tool delta / done）
  ④ 错误          统一错误类型（限流 / 超时 / 内容过滤 / 参数错）
  ⑤ 参数          统一 temperature / max_tokens / 推理开关（能映射就映射）
```

**要点**：

1. **差异是真实存在的** —— 各家工具调用格式、流式协议、错误码都不同；不要假装它们一样。
2. **抽象层要做「能力查询」** —— 某个模型支不支持工具调用/多模态（见 Pi 的 `pi-ai` 统一 LLM API）。
3. **不要在抽象层做业务判断** —— 它只管「翻译与适配」。
4. **版本要标** —— 模型能力随版本变。

## 2. 最小模板

```python
# 统一 LLM API 的最小抽象：两个适配器映射到同一个接口
class LLMClient:
    def chat(self, messages, tools=None) -> dict: raise NotImplementedError

class MockA(LLMClient):          # 模型 A：tool 调用用 "function_call"
    def chat(self, messages, tools=None):
        return {"text": None, "call": {"tool": "calc", "args": {"expr": "1+1"}}}

class MockB(LLMClient):          # 模型 B：tool 调用用 "tool_calls" 列表
    def chat(self, messages, tools=None):
        return {"text": None, "calls": [{"name": "calc", "arguments": {"expr": "1+1"}}]}

def normalize(resp: dict):
    """把两种格式归一化成 {tool, args}"""
    if "call" in resp: return resp["call"]
    if "calls" in resp: return {"tool": resp["calls"][0]["name"], "args": resp["calls"][0]["arguments"]}
    return {"text": resp.get("text")}

print(normalize(MockA().chat([])))
print(normalize(MockB().chat([])))
assert normalize(MockA().chat([])) == normalize(MockB().chat([]))
```

## 3. 变体与权衡

| 变体 | 适用场景 | 代价 | 何时不用 |
|---|---|---|---|
| 不抽象（直连 SDK） | 单模型 | 换模型要改代码 | 多模型 |
| 薄适配层 | 2–3 个模型 | 要写适配 | — |
| 统一抽象层（如 pi-ai） | 多模型 | 抽象成本 | 单模型项目 |

**选择判据**：**会换模型就抽象；只用一个模型就别过度设计。**

## 4. 坑与边界

- ⚠️ **假设所有模型能力一致** —— 工具调用/多模态支持不同。
- ⚠️ **在抽象层做业务逻辑** —— 职责不清。
- ⚠️ **不标模型版本** —— 行为差异无法归因。
- ⚠️ **抽象后丢失原始错误** —— 排障困难。

## 5. 面试问答

**Q：模型接入抽象层怎么设计？**

**A**：统一五个面：消息模型、工具调用（定义/意图/结果）、流式事件、错误类型、参数映射；再加一个「能力查询」（这个模型支不支持工具/多模态）。抽象层只做翻译适配，不做业务判断，而且要保留原始错误便于排障。

> **追问**：怎么处理模型间工具调用格式差异？
> **答**：归一化成内部的 {tool, args} 结构；未支持的模型就降级（比如用文本解析）。换模型时业务层不改。

## 6. 关联卡片

- [[06-权限与安全模型-最小权限沙箱审计]]
- [[09-多前端与协议适配-TUI-IDE-HTTP]]
- 深潜层：[[D7-工具与协议生态]]（FC 差异）
- 本地资产：`../learning-docs/pi/03-pi-ai统一LLM-API.md`

## 待补 TODO

- [ ] 补 Pi 的 pi-ai 统一 LLM API 的设计要点
- [ ] 补各家差异的对照（标版本）
- [ ] 补能力查询接口
