"""
M03 / 04 — 大工具结果的处理：裁剪 / 分页 / 落盘引用
验证：一万行日志不整段塞回上下文 —— 三种手段各自的返回结构与「怎么看完整」的路径
跑法：python code/M03/tool_output_trim.py
依赖：标准库
"""
from __future__ import annotations
import json
import os
import tempfile


def trim(lines: list[str], max_lines: int = 40, head: int = 10, tail: int = 20) -> dict:
    """① 工具层裁剪：保留头部 + 错误行 + 尾部，并告知省略了多少。"""
    if len(lines) <= max_lines:
        return {"ok": True, "data": lines, "truncated": False,
                "meta": {"total": len(lines), "shown": len(lines)}}
    errs = [l for l in lines if "ERROR" in l][:10]
    picked = lines[:head] + errs + lines[-tail:]
    return {"ok": True, "data": picked, "truncated": True,
            "meta": {"total": len(lines), "shown": len(picked),
                     "omitted": len(lines) - len(picked),
                     "hint": "完整结果可用 page 参数分页，或用二级工具 search_logs 检索"}}


def page(lines: list[str], page_no: int = 1, size: int = 50) -> dict:
    """② 分页：带 has_next / total，模型知道怎么翻。"""
    start = (page_no - 1) * size
    return {"ok": True, "data": lines[start:start + size],
            "meta": {"page": page_no, "size": size, "total": len(lines),
                     "has_next": start + size < len(lines)}}


def offload(lines: list[str]) -> dict:
    """④ 落盘 + 引用：上下文只放摘要与路径，要细节时用 read_file 读回。"""
    path = os.path.join(tempfile.gettempdir(), "tool_output_full.log")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return {"ok": True, "truncated": True,
            "data": lines[:5],
            "meta": {"file": path, "total": len(lines),
                     "hint": f"用 read_file('{path}', offset, limit) 查看细节"}}


def search_logs(lines: list[str], keyword: str, limit: int = 20) -> dict:
    """③ 二级工具：让模型自己按关键词找。"""
    hit = [(i, l) for i, l in enumerate(lines) if keyword in l][:limit]
    return {"ok": True, "data": [{"line": i, "text": l} for i, l in hit],
            "meta": {"keyword": keyword, "hits": len(hit)}}


if __name__ == "__main__":
    logs = [f"2026-12-18 line {i} ok" for i in range(10000)] + ["2026-12-18 ERROR disk full"]

    t = trim(logs)
    print("[裁剪] total=%d shown=%d omitted=%d" %
          (t["meta"]["total"], t["meta"]["shown"], t["meta"]["omitted"]))
    assert t["truncated"] and any("ERROR" in l for l in t["data"])

    p = page(logs, page_no=1)
    print("[分页] page=%d size=%d total=%d has_next=%s" %
          (p["meta"]["page"], p["meta"]["size"], p["meta"]["total"], p["meta"]["has_next"]))
    assert p["meta"]["has_next"]
    last = page(logs, page_no=201)
    print("[分页 末页] has_next=%s" % last["meta"]["has_next"]); assert last["meta"]["has_next"] is False

    s = search_logs(logs, "ERROR")
    print("[二级工具] hits=%d → %s" % (s["meta"]["hits"], s["data"][0]["text"][:40]))
    assert s["meta"]["hits"] == 1

    o = offload(logs)
    print("[落盘] file=%s total=%d" % (o["meta"]["file"], o["meta"]["total"]))
    assert os.path.exists(o["meta"]["file"])

    # 整段塞回的真实代价（示意）：上下文里多出 10001 行文本
    raw_tokens = sum(len(l) for l in logs) // 4
    print("\n整段塞回约 %d token（按 4 字符/token 粗估）；裁剪后约 %d token"
          % (raw_tokens, sum(len(l) for l in t["data"]) // 4))
    print("自测通过")
