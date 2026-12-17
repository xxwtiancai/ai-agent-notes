"""
M03 / 06 — 一个能被真实 client 连上的 MCP Server（纯标准库，stdio JSON-RPC）
验证：三种原语（tools / resources / prompts）+ initialize 握手 + 工具调用
跑法：
  python code/M03/mcp_server.py --selftest   # 自测三种原语
  python code/M03/mcp_server.py              # 作为 stdio server 等待 JSON-RPC 请求
依赖：标准库
"""
from __future__ import annotations
import json
import sys

PROTOCOL_VERSION = "2025-06-18"   # 以规范原文为准，见卡片「待核实」

# ----------------------------------------------------------------- 原语定义

def _weather(args):
    city = args.get("city", "")
    data = {"北京": "晴 6°C", "上海": "多云 11°C", "深圳": "小雨 19°C"}
    if city not in data:
        return {"isError": True,
                "content": [{"type": "text", "text": f"未知城市 {city}，可选：{list(data)}"}]}
    return {"content": [{"type": "text", "text": f"{city} {data[city]}"}]}


def _calc(args):
    expr = str(args.get("expr", ""))
    if not all(c in "0123456789+-*/(). " for c in expr):
        return {"isError": True, "content": [{"type": "text", "text": "表达式不合法"}]}
    return {"content": [{"type": "text", "text": str(eval(expr, {"__builtins__": {}}, {}))}]}


TOOLS = [
    {"name": "get_weather", "description": "查询城市天气。用于问天气；不要用于查历史天气。",
     "inputSchema": {"type": "object", "properties": {"city": {"type": "string",
                     "description": "城市名，如 北京"}}, "required": ["city"]},
     "handler": _weather},
    {"name": "calc", "description": "计算四则运算表达式。用于算术；不要用于单位换算。",
     "inputSchema": {"type": "object", "properties": {"expr": {"type": "string",
                     "description": "如 120-28"}}, "required": ["expr"]},
     "handler": _calc},
]

RESOURCES = {"file:///policy/leave.md": "# 请假制度\n年假 5 天，病假 10 天。"}
PROMPTS = {"summarize": "请用三句话总结下面的内容：\n{text}"}

TOOL_MAP = {t["name"]: t for t in TOOLS}


def handle(method: str, params: dict) -> dict:
    """JSON-RPC 方法分发。返回 result 或抛异常（由上层包成 error）。"""
    if method == "initialize":
        return {"protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}, "resources": {}, "prompts": {}},
                "serverInfo": {"name": "demo-mcp-server", "version": "0.1.0"}}
    if method == "tools/list":
        return {"tools": [{k: v for k, v in t.items() if k != "handler"} for t in TOOLS]}
    if method == "tools/call":
        name = params.get("name")
        if name not in TOOL_MAP:
            raise KeyError(f"unknown tool {name}")
        return TOOL_MAP[name]["handler"](params.get("arguments", {}))
    if method == "resources/list":
        return {"resources": [{"uri": u, "name": u.rsplit("/", 1)[-1]} for u in RESOURCES]}
    if method == "resources/read":
        uri = params.get("uri")
        if uri not in RESOURCES:
            raise KeyError(f"unknown resource {uri}")
        return {"contents": [{"uri": uri, "mimeType": "text/markdown", "text": RESOURCES[uri]}]}
    if method == "prompts/list":
        return {"prompts": [{"name": n} for n in PROMPTS]}
    if method == "prompts/get":
        name = params.get("name")
        if name not in PROMPTS:
            raise KeyError(f"unknown prompt {name}")
        return {"messages": [{"role": "user", "content": {"type": "text",
                "text": PROMPTS[name].format(**params.get("arguments", {"text": ""}))}}]}
    raise KeyError(f"unknown method {method}")


def _wrap(msg: dict) -> dict:
    resp = {"jsonrpc": "2.0", "id": msg.get("id")}
    try:
        resp["result"] = handle(msg.get("method", ""), msg.get("params", {}))
    except KeyError as e:
        resp["error"] = {"code": -32601 if "method" in str(e) else -32602, "message": str(e)}
    return resp


def serve_stdio() -> None:
    """每行一条 JSON-RPC 消息（stdio 传输的常见实现）。"""
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            print(json.dumps({"jsonrpc": "2.0", "id": None,
                              "error": {"code": -32700, "message": "parse error"}}), flush=True)
            continue
        print(json.dumps(_wrap(msg), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        assert _wrap({"id": 1, "method": "initialize", "params": {}})["result"]["protocolVersion"]
        assert len(_wrap({"id": 2, "method": "tools/list", "params": {}})["result"]["tools"]) == 2
        r = _wrap({"id": 3, "method": "tools/call",
                   "params": {"name": "get_weather", "arguments": {"city": "北京"}}})
        print("tools/call →", r["result"]["content"][0]["text"])
        res = _wrap({"id": 4, "method": "resources/read",
                     "params": {"uri": "file:///policy/leave.md"}})
        print("resources/read →", res["result"]["contents"][0]["text"].replace("\n", " / "))
        p = _wrap({"id": 5, "method": "prompts/get",
                   "params": {"name": "summarize", "arguments": {"text": "年假5天"}}})
        print("prompts/get →", p["result"]["messages"][0]["content"]["text"])
        err = _wrap({"id": 6, "method": "tools/call", "params": {"name": "nope", "arguments": {}}})
        assert "error" in err
        print("未知工具 →", err["error"]["message"])
        print("自测通过：握手 / 2 tools / 1 resource / 1 prompt / 错误处理")
    else:
        serve_stdio()
