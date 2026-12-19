"""
D7 / 03-MCP协议实现 — 最小 MCP Server（JSON-RPC 2.0，2 tools + 1 resource + 1 prompt）
验证：MCP 的三种原语（tools/resources/prompts）可由一个无依赖的 JSON-RPC 服务端完整提供：
initialize 握手、tools/list 与 tools/call、resources/list 与 resources/read、prompts/list 与 prompts/get，
并可经 stdio 逐行收发；错误按 JSON-RPC 约定返回（03-MCP协议实现/01、03）。
跑法：python deep-dives/D7-工具与协议生态/code/03_mcp_server.py（自测）；加 --stdio 作为子进程服务
依赖：仅 Python 标准库
"""
import json
import sys

SERVER_INFO = {"name": "notes-demo", "version": "0.1.0"}
PROTOCOL = "2025-06-18"

TOOLS = {
    "add": {"description": "两个整数相加", "inputSchema": {"type": "object",
            "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
            "required": ["a", "b"]}},
    "word_count": {"description": "统计文本的字数（按空白切分）",
                   "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}},
                                   "required": ["text"]}},
}
RESOURCES = {"notes://welcome": {"name": "welcome", "mimeType": "text/markdown",
                                 "text": "# 欢迎\n这是 notes-demo 的示例资源。"}}
PROMPTS = {"summarize": {"description": "给一段文本生成摘要请求", "arguments": [{"name": "text", "required": True}]}}


def err(rid, code, message):
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


def ok(rid, result):
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def call_tool(name, arguments):
    if name == "add":
        return [{"type": "text", "text": str(int(arguments["a"]) + int(arguments["b"]))}]
    if name == "word_count":
        return [{"type": "text", "text": str(len(str(arguments.get("text", "")).split()))}]
    raise KeyError(name)


def handle(msg):
    """处理一条 JSON-RPC 消息；通知（无 id）返回 None。"""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or "method" not in msg:
        return err(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid Request")
    rid, method, params = msg.get("id"), msg["method"], msg.get("params") or {}
    if rid is None:
        return None                                    # notification：不回复
    try:
        if method == "initialize":
            return ok(rid, {"protocolVersion": PROTOCOL, "serverInfo": SERVER_INFO,
                            "capabilities": {"tools": {}, "resources": {}, "prompts": {}}})
        if method == "tools/list":
            return ok(rid, {"tools": [{"name": k, **v} for k, v in TOOLS.items()]})
        if method == "tools/call":
            name = params.get("name")
            if name not in TOOLS:
                return err(rid, -32602, f"Unknown tool: {name}")
            args = params.get("arguments") or {}
            missing = [r for r in TOOLS[name]["inputSchema"].get("required", []) if r not in args]
            if missing:
                return ok(rid, {"content": [{"type": "text", "text": f"缺少参数 {missing}"}], "isError": True})
            return ok(rid, {"content": call_tool(name, args), "isError": False})
        if method == "resources/list":
            return ok(rid, {"resources": [{"uri": u, "name": v["name"], "mimeType": v["mimeType"]}
                                          for u, v in RESOURCES.items()]})
        if method == "resources/read":
            uri = params.get("uri")
            if uri not in RESOURCES:
                return err(rid, -32602, f"Unknown resource: {uri}")
            return ok(rid, {"contents": [{"uri": uri, "mimeType": RESOURCES[uri]["mimeType"],
                                          "text": RESOURCES[uri]["text"]}]})
        if method == "prompts/list":
            return ok(rid, {"prompts": [{"name": k, **v} for k, v in PROMPTS.items()]})
        if method == "prompts/get":
            name = params.get("name")
            if name not in PROMPTS:
                return err(rid, -32602, f"Unknown prompt: {name}")
            text = (params.get("arguments") or {}).get("text", "")
            return ok(rid, {"description": PROMPTS[name]["description"],
                            "messages": [{"role": "user", "content": {"type": "text",
                                                                         "text": f"请用三句话总结：{text}"}}]})
        return err(rid, -32601, f"Method not found: {method}")
    except (KeyError, TypeError, ValueError) as e:
        return err(rid, -32602, f"Invalid params: {e}")


def serve_stdio():
    """stdio 传输：每行一条 JSON-RPC 消息，回复同样按行输出。"""
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            print(json.dumps(err(None, -32700, "Parse error")), flush=True)
            continue
        resp = handle(msg)
        if resp is not None:
            print(json.dumps(resp, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    if "--stdio" in sys.argv:
        serve_stdio()
        sys.exit(0)
    # —— 进程内自测 ——
    r = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert r["result"]["protocolVersion"] == PROTOCOL and set(r["result"]["capabilities"]) == {"tools", "resources", "prompts"}
    tools = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"]
    assert {t["name"] for t in tools} == {"add", "word_count"} and all("inputSchema" in t for t in tools)
    assert handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                   "params": {"name": "add", "arguments": {"a": 2, "b": 40}}})["result"]["content"][0]["text"] == "42"
    miss = handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                   "params": {"name": "word_count", "arguments": {}}})["result"]
    assert miss["isError"] is True and "缺少参数" in miss["content"][0]["text"]
    res = handle({"jsonrpc": "2.0", "id": 5, "method": "resources/read",
                  "params": {"uri": "notes://welcome"}})["result"]["contents"][0]
    assert res["mimeType"] == "text/markdown" and "欢迎" in res["text"]
    pr = handle({"jsonrpc": "2.0", "id": 6, "method": "prompts/get",
                 "params": {"name": "summarize", "arguments": {"text": "季度营收"}}})["result"]["messages"][0]
    assert pr["role"] == "user" and "季度营收" in pr["content"]["text"]
    assert handle({"jsonrpc": "2.0", "id": 7, "method": "nope"})["error"]["code"] == -32601
    assert handle({"jsonrpc": "2.0", "id": 8, "method": "resources/read", "params": {"uri": "x"}})["error"]["code"] == -32602
    assert handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    print("PASS: 自测通过（initialize / 2 tools / 1 resource / 1 prompt / 错误码）；--stdio 可作子进程服务")
