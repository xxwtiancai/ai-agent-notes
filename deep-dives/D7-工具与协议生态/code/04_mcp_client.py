"""
D7 / 03-MCP协议实现 — MCP Client 实现（stdio 传输 + JSON-RPC 请求/响应配对）
验证：Client 启动 Server 子进程 → initialize 握手 → 按 id 配对响应（含超时/错误/通知）→
依次调用 tools/list、tools/call、resources/read、prompts/get，能拿到三原语结果（03/02、04）。
跑法：python deep-dives/D7-工具与协议生态/code/04_mcp_client.py
依赖：仅 Python 标准库（子进程使用同目录 03_mcp_server.py --stdio）
"""
import json
import os
import select
import subprocess
import sys
import time

SERVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "03_mcp_server.py")


class MCPClient:
    def __init__(self, cmd, timeout=5.0):
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True, bufsize=1)
        self.timeout = timeout
        self._id = 0
        self.notifications = []

    def _readline(self, deadline):
        remain = deadline - time.time()
        if remain <= 0:
            return None
        r, _, _ = select.select([self.proc.stdout], [], [], remain)
        if not r:
            return None
        return self.proc.stdout.readline()

    def request(self, method, params=None):
        self._id += 1
        rid = self._id
        msg = {"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}}
        self.proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()
        deadline = time.time() + self.timeout
        while True:
            line = self._readline(deadline)
            if not line:
                raise TimeoutError(f"{method} 超时或服务端退出")
            try:
                resp = json.loads(line)
            except json.JSONDecodeError:
                continue
            if resp.get("id") == rid:
                if "error" in resp:
                    raise RuntimeError(f"{method}: {resp['error']['code']} {resp['error']['message']}")
                return resp["result"]
            if resp.get("id") is None:
                self.notifications.append(resp)      # 通知不占请求 id，先存起来

    def notify(self, method, params=None):
        self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": method, "params": params or {}}) + "\n")
        self.proc.stdin.flush()

    def call_tool(self, name, arguments):
        r = self.request("tools/call", {"name": name, "arguments": arguments})
        text = r["content"][0]["text"]
        return (None, text) if r.get("isError") else (text, None)

    def close(self):
        try:
            self.proc.stdin.close()
        finally:
            self.proc.terminate()
            self.proc.wait(timeout=3)


if __name__ == "__main__":
    c = MCPClient([sys.executable, SERVER, "--stdio"])
    try:
        # 1) 握手
        init = c.request("initialize", {"clientInfo": {"name": "demo-client", "version": "0.1"},
                                        "protocolVersion": "2025-06-18"})
        assert init["serverInfo"]["name"] == "notes-demo"
        assert {"tools", "resources", "prompts"} <= set(init["capabilities"])
        c.notify("notifications/initialized")

        # 2) tools：列出 2 个工具，并真实调用成功/失败两条路径
        tools = c.request("tools/list")["tools"]
        assert [t["name"] for t in tools] == ["add", "word_count"]
        val, error = c.call_tool("add", {"a": 17, "b": 25})
        assert val == "42" and error is None
        val, error = c.call_tool("word_count", {"text": "one two three"})
        assert val == "3" and error is None
        val, error = c.call_tool("word_count", {})
        assert val is None and "缺少参数" in error          # 工具级错误用 isError，不抛协议错误

        # 3) 协议级错误：未知工具 → JSON-RPC error，由 client 抛 RuntimeError
        try:
            c.request("tools/call", {"name": "drop_db", "arguments": {}})
            raise SystemExit("应返回 error")
        except RuntimeError as e:
            assert "Unknown tool" in str(e)

        # 4) resource 读取
        contents = c.request("resources/read", {"uri": "notes://welcome"})["contents"]
        assert contents[0]["uri"] == "notes://welcome" and "欢迎" in contents[0]["text"]
        uris = [r["uri"] for r in c.request("resources/list")["resources"]]
        assert uris == ["notes://welcome"]

        # 5) prompt 模板获取
        p = c.request("prompts/get", {"name": "summarize", "arguments": {"text": "毛利率提升 2%"}})
        assert p["messages"][0]["role"] == "user" and "毛利率提升 2%" in p["messages"][0]["content"]["text"]
        assert [x["name"] for x in c.request("prompts/list")["prompts"]] == ["summarize"]

        # 6) 多次请求 id 严格配对（交错发出后按 id 回收，不串响应）
        c.notify("notifications/ping")
        assert c.request("tools/call", {"name": "add", "arguments": {"a": 1, "b": 2}})["content"][0]["text"] == "3"
        assert c.request("tools/call", {"name": "add", "arguments": {"a": 10, "b": 20}})["content"][0]["text"] == "30"
        assert c._id == 12
        print("PASS: 握手 + 2 tools + 1 resource + 1 prompt 经 stdio 真实往返；错误分级与 id 配对正确")
    finally:
        c.close()
