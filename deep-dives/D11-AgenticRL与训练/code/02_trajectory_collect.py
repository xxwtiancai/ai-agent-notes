"""
D11 / 02-轨迹数据 — 轨迹收集与清洗
验证：原始轨迹不能直接拿来训：要先按"完整/成功/格式合法"筛、去重、脱敏、去掉死循环与截断样本，
并保留被拒原因计数以便回溯；留下的才是能进数据集的干净样本（02/01、03、06、07）。
跑法：python deep-dives/D11-AgenticRL与训练/code/02_trajectory_collect.py
依赖：仅 Python 标准库
"""
import hashlib
import json
import re

PHONE = re.compile(r"1[3-9]\d{9}")


def make_raw():
    raw = []
    # 60 条正常成功轨迹
    for i in range(60):
        raw.append({"id": f"g{i:03d}", "turns": [
            {"role": "user", "text": f"请处理工单 T{i:04d} 的退款"},
            {"role": "assistant", "text": f"已处理工单 T{i:04d}，退款 50 元。"}],
            "success": True, "reward": 1.0, "truncated": False, "loop": False})
    # 15 条与 g000 完全重复（同提示同回答，仅 id 不同）
    for i in range(15):
        dup = json.loads(json.dumps(raw[0]))
        dup["id"] = f"dup{i:02d}"
        raw.append(dup)
    # 10 条含手机号（应保留但必须脱敏）
    for i in range(10):
        raw.append({"id": f"pii{i:02d}", "turns": [
            {"role": "user", "text": f"客户手机 1380000{i:04d}，请核对订单 A100{i}"},
            {"role": "assistant", "text": "已核对订单信息并记录。"}],
            "success": True, "reward": 1.0, "truncated": False, "loop": False})
    # 8 条截断（最后一条空回复）
    for i in range(8):
        raw.append({"id": f"tr{i:02d}", "turns": [{"role": "user", "text": f"查询订单 B{i}"},
                                                  {"role": "assistant", "text": ""}],
                    "success": True, "reward": 1.0, "truncated": True, "loop": False})
    # 5 条死循环（同一步重复 30 次）
    for i in range(5):
        raw.append({"id": f"lp{i:02d}", "turns": [{"role": "user", "text": "帮我重试支付"}],
                    "loop": True, "success": True, "reward": 1.0, "truncated": False,
                    "repeat": 30})
    # 2 条工具调用 JSON 非法（坏格式）
    for i in range(2):
        raw.append({"id": f"bad{i:02d}", "turns": [
            {"role": "user", "text": "调用工具查库存"},
            {"role": "assistant", "text": '{"tool": "get_stock", "args": {qty: 3}'}],
            "success": True, "reward": 1.0, "truncated": False, "loop": False})
    return raw


def fingerprint(rec):
    """按"首条用户消息 + 最终回答"归一化后取哈希——同一请求同一答案只留一份。"""
    user = rec["turns"][0]["text"].strip()
    final = rec["turns"][-1]["text"].strip()
    return hashlib.sha256((user + "||" + final).encode()).hexdigest()[:16]


def tool_json_ok(rec):
    for t in rec["turns"]:
        if t["role"] == "assistant" and t["text"].lstrip().startswith("{"):
            try:
                json.loads(t["text"])
            except json.JSONDecodeError:
                return False
    return True


def clean(raw):
    stats = {"raw": len(raw), "duplicate": 0, "truncated": 0, "loop": 0, "bad_format": 0, "redacted": 0}
    kept, seen = [], set()
    for rec in raw:
        if rec.get("truncated") or not rec["turns"][-1]["text"].strip():
            stats["truncated"] += 1
            continue
        if rec.get("loop") or rec.get("repeat", 0) > 5:
            stats["loop"] += 1
            continue
        if not tool_json_ok(rec):
            stats["bad_format"] += 1
            continue
        if not rec.get("success"):
            stats.setdefault("unsuccessful", 0)
            stats["unsuccessful"] += 1
            continue
        fp = fingerprint(rec)
        if fp in seen:
            stats["duplicate"] += 1
            continue
        seen.add(fp)
        turns, hit = [], False
        for t in rec["turns"]:
            text = PHONE.sub("[PHONE]", t["text"])
            if text != t["text"]:
                hit = True
            turns.append(dict(t, text=text))
        if hit:
            stats["redacted"] += 1
        kept.append({"id": rec["id"], "turns": turns, "reward": rec["reward"], "fp": fp})
    return kept, stats


if __name__ == "__main__":
    raw = make_raw()
    assert len(raw) == 100
    kept, stats = clean(raw)

    # 1) 过滤计数与预期一致：去重 15、截断 8、循环 5、坏格式 2 → 留 70
    assert stats["duplicate"] == 15 and stats["truncated"] == 8 and stats["loop"] == 5
    assert stats["bad_format"] == 2 and len(kept) == 70, stats
    assert stats["raw"] == len(kept) + stats["duplicate"] + stats["truncated"] + stats["loop"] + stats["bad_format"]

    # 2) 无重复、格式合法、无截断
    fps = [k["fp"] for k in kept]
    assert len(fps) == len(set(fps))
    assert all(t["text"].strip() for k in kept for t in k["turns"])
    assert all(tool_json_ok(k) for k in kept)
    assert sum(1 for k in kept if k["id"].startswith("g")) == 60
    assert sum(1 for k in kept if k["id"].startswith("pii")) == 10

    # 3) 脱敏：原文手机号不出现在数据集任何位置，且计数被记录
    blob = json.dumps(kept, ensure_ascii=False)
    assert "1380000" not in blob and "[PHONE]" in blob
    assert stats["redacted"] == 10

    # 4) 可写出 JSONL：每行一条可解析样本（训练管线消费格式）
    lines = [json.dumps(k, ensure_ascii=False) for k in kept]
    assert len(lines) == 70 and all(json.loads(l)["turns"] for l in lines)
    assert all(l.count("\n") == 0 for l in lines)

    # 5) 失败轨迹默认不入正样本集：追加一条 success=False → 被单独归类而不是混进 SFT 集
    raw2 = raw + [{"id": "fail1", "turns": [{"role": "user", "text": "查余额"},
                                            {"role": "assistant", "text": "失败了"}],
                   "success": False, "reward": 0.0, "truncated": False, "loop": False}]
    kept2, stats2 = clean(raw2)
    assert len(kept2) == 70 and stats2["unsuccessful"] == 1

    print(f"PASS: 100 原始 → 70 干净（去重 {stats['duplicate']} / 截断 {stats['truncated']} / "
          f"循环 {stats['loop']} / 坏格式 {stats['bad_format']}）；脱敏 {stats['redacted']} 条")
