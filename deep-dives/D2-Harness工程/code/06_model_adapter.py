"""
D2 / 07-01-02 — 统一 LLM API：抹平两家模型的工具调用差异
验证：
  1) OpenAI 风格(tool_calls+JSON 字符串参数) 与 Anthropic 风格(content blocks+dict 参数)
     解析为同一个内部结构 ModelReply
  2) 内部消息再分别序列化为两家请求（tools schema / tool_result 形态）
  3) 参数 JSON 损坏时不崩溃，转为 ToolCall.arg_error，交给上层决定重试/报错
跑法：python deep-dives/D2-Harness工程/code/06_model_adapter.py
依赖：标准库
"""
import json
from dataclasses import dataclass, field


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict = field(default_factory=dict)
    arg_error: str = ""


@dataclass
class ModelReply:
    text: str
    tool_calls: list[ToolCall]
    stop: str                 # "tool_calls" | "end"


OPENAI_RAW = {"choices": [{"finish_reason": "tool_calls", "message": {
    "role": "assistant", "content": None,
    "tool_calls": [{"id": "call_1", "type": "function",
                    "function": {"name": "get_weather", "arguments": json.dumps({"city": "北京"})}}]}}]}

ANTHROPIC_RAW = {"stop_reason": "tool_use", "content": [
    {"type": "text", "text": "我来查一下天气"},
    {"type": "tool_use", "id": "toolu_1", "name": "get_weather", "input": {"city": "北京"}}]}

TOOLS_INTERNAL = [{"name": "get_weather", "description": "查天气",
                   "parameters": {"type": "object",
                                  "properties": {"city": {"type": "string"}},
                                  "required": ["city"]}}]


def parse_reply(provider: str, raw: dict) -> ModelReply:
    """把两家响应归一为 ModelReply；参数坏掉不抛异常。"""
    if provider == "openai":
        msg = raw["choices"][0]["message"]
        calls = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function", {})
            try:
                args = json.loads(fn.get("arguments") or "{}")
                err = ""
            except json.JSONDecodeError:
                args, err = {}, "invalid_json"
            calls.append(ToolCall(tc.get("id", ""), fn.get("name", ""), args, err))
        stop = "tool_calls" if raw["choices"][0].get("finish_reason") == "tool_calls" else "end"
        return ModelReply(msg.get("content") or "", calls, stop)
    if provider == "anthropic":
        text, calls = [], []
        for block in raw.get("content", []):
            if block["type"] == "text":
                text.append(block["text"])
            elif block["type"] == "tool_use":
                calls.append(ToolCall(block["id"], block["name"], dict(block.get("input") or {})))
        stop = "tool_calls" if raw.get("stop_reason") == "tool_use" else "end"
        return ModelReply("\n".join(text), calls, stop)
    raise ValueError(f"unknown provider: {provider}")


def build_request(provider: str, messages: list[dict], tools: list[dict]) -> dict:
    """内部消息 → 某一家请求体。messages 里 tool 结果用 canonical {role:tool,...} 表示。"""
    if provider == "openai":
        out = []
        for m in messages:
            if m["role"] == "assistant":
                item = {"role": "assistant", "content": m.get("text", "")}
                if m.get("tool_calls"):
                    item["tool_calls"] = [
                        {"id": c["id"], "type": "function", "function": {
                            "name": c["name"],
                            "arguments": json.dumps(c.get("arguments", {}), ensure_ascii=False)}}
                        for c in m["tool_calls"]]
                out.append(item)
            elif m["role"] == "tool":
                out.append({"role": "tool", "tool_call_id": m["tool_call_id"],
                            "content": m["content"]})
            else:
                out.append({"role": m["role"], "content": m.get("content", "")})
        return {"messages": out, "tools": [
            {"type": "function", "function": {"name": t["name"], "description": t["description"],
                                              "parameters": t["parameters"]}} for t in tools]}
    if provider == "anthropic":
        out, tool_results = [], []
        for m in messages:
            if m["role"] == "tool":
                tool_results.append({"type": "tool_result", "tool_use_id": m["tool_call_id"],
                                     "content": m["content"]})
            elif m["role"] == "assistant":
                blocks = []
                if m.get("text"):
                    blocks.append({"type": "text", "text": m["text"]})
                blocks += [{"type": "tool_use", "id": c["id"], "name": c["name"],
                            "input": c.get("arguments", {})} for c in m.get("tool_calls", [])]
                out.append({"role": "assistant", "content": blocks})
            else:
                out.append({"role": m["role"], "content": m["content"]})
        if tool_results:
            out.append({"role": "user", "content": tool_results})
        return {"messages": out, "tools": [
            {"name": t["name"], "description": t["description"], "input_schema": t["parameters"]}
            for t in tools]}
    raise ValueError(f"unknown provider: {provider}")


if __name__ == "__main__":
    a, b = parse_reply("openai", OPENAI_RAW), parse_reply("anthropic", ANTHROPIC_RAW)
    assert a.tool_calls[0].name == b.tool_calls[0].name == "get_weather"
    assert a.tool_calls[0].arguments == b.tool_calls[0].arguments == {"city": "北京"}
    assert a.stop == b.stop == "tool_calls"
    assert a.tool_calls[0].arg_error == ""

    bad = parse_reply("openai", {"choices": [{"finish_reason": "tool_calls", "message": {
        "tool_calls": [{"id": "c2", "function": {"name": "get_weather", "arguments": "{city:"}}]}}]})
    assert bad.tool_calls[0].arg_error == "invalid_json" and bad.tool_calls[0].arguments == {}

    conv = [{"role": "user", "content": "北京天气"},
            {"role": "assistant", "text": a.text, "tool_calls": [
                {"id": "call_1", "name": "get_weather", "arguments": {"city": "北京"}}]},
            {"role": "tool", "tool_call_id": "call_1", "content": "晴 25℃"}]
    ro = build_request("openai", conv, TOOLS_INTERNAL)
    ra = build_request("anthropic", conv, TOOLS_INTERNAL)
    assert json.loads(ro["messages"][1]["tool_calls"][0]["function"]["arguments"]) == {"city": "北京"}
    assert ro["messages"][2] == {"role": "tool", "tool_call_id": "call_1", "content": "晴 25℃"}
    assert ro["tools"][0]["type"] == "function" and ro["tools"][0]["function"]["parameters"]["required"] == ["city"]
    assert ra["messages"][1]["content"][0]["input"] == {"city": "北京"}
    assert ra["messages"][2]["content"][0]["type"] == "tool_result"
    assert ra["messages"][2]["content"][0]["tool_use_id"] == "call_1"
    assert ra["tools"][0]["input_schema"]["properties"]["city"]["type"] == "string"

    try:
        build_request("unknown", conv, TOOLS_INTERNAL)
        raise SystemExit("应抛 ValueError")
    except ValueError:
        pass
    print("两家响应 → 同一内部结构:", a.tool_calls[0])
    print("参数坏 JSON →", bad.tool_calls[0])
    print("结论：模型适配层只做「归一化 + 序列化」，工具语义归 D7；换模型不改业务代码")
