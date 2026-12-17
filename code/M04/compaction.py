"""
M04 / 04-05 — 带不可压缩清单的压缩器
验证：压缩后「关键约束」必须原样保留（自测断言 100% 保留），否则回退
跑法：python code/M04/compaction.py
依赖：标准库
"""
from __future__ import annotations

# 不可压缩清单：四类内容「原样保留」，不许改写
KEEP_VERBATIM = [
    "不要用表格",          # 用户明确约束
    "预算不超过 100",      # 用户明确约束
    "必须中文",            # 用户明确约束
    "选方案 A，因为 B 的兼容性差",   # 已做决策 + 理由
    "目标：总结 30 页报告，500 字以内",  # 任务目标 + 验收标准
    "不能执行删除操作",    # 权限边界
]


def extract_must_keep(history: list[str]) -> list[str]:
    """从历史里挑出属于不可压缩清单的条目（原样保留）"""
    return [m for m in KEEP_VERBATIM if any(m in h for h in history)]


def compress(history: list[str], keep_last: int = 4, summarize=None):
    """压缩：清单项原样保留 + 旧内容摘要 + 最近 N 条原文。返回 (新上下文, 被压掉的条数)"""
    must = extract_must_keep(history)
    cut = max(0, len(history) - keep_last)
    old, recent = history[:cut], history[cut:]
    summary = summarize(old) if summarize else f"（旧对话 {len(old)} 条已压缩）"
    new_ctx = (["[不可压缩] " + "；".join(must)] if must else []) + [f"[历史摘要] {summary}"] + recent
    return new_ctx, len(old)


def verify(new_ctx: list[str], must: list[str]) -> bool:
    """自测：清单里的每一条都还在（原样，子串匹配）"""
    joined = "\n".join(new_ctx)
    return all(m in joined for m in must)


if __name__ == "__main__":
    history = [
        "用户：不要用表格", "用户：预算不超过 100", "用户：必须中文",
        "用户：选方案 A，因为 B 的兼容性差", "用户：目标：总结 30 页报告，500 字以内",
        "系统：不能执行删除操作",
        "讨论方案 A 的细节", "讨论方案 B 的细节", "确认了时间线", "最后一句用户输入",
    ]
    must = extract_must_keep(history)
    new_ctx, cut = compress(history, keep_last=3,
                            summarize=lambda old: "讨论了 A/B 方案细节，确认时间线")
    print("被压掉:", cut, "条；保留原文:", 3, "条；不可压缩:", len(must), "条")
    print("\n压缩后上下文：")
    for line in new_ctx:
        print("  ", line)

    ok = verify(new_ctx, must)
    print("\n关键约束 100% 保留？", ok)
    assert ok, "压缩把不可压缩清单里的内容弄丢了！"

    # 反例：一个「不做清单」的朴素摘要会丢约束
    naive = ["[摘要] 讨论了方案和时间线", history[-1]]
    assert not verify(naive, must), "朴素摘要应该会丢约束"
    print("反例：朴素摘要会丢约束 →", verify(naive, must))
    print("\n自测通过")
