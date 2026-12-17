"""
M02 / 06 — 死循环三层防护：检测 4 条 + 恢复 3 档
验证：只设 max_steps 不够；重复调用 / 停滞 / 预算都能被单独触发，并给对应恢复档位
跑法：python code/M02/loop_guard.py
依赖：标准库
"""
from __future__ import annotations
from collections import deque
import hashlib


class LoopGuard:
    """检测：硬上限 / 重复调用 / 停滞 / token 预算；恢复：mild / medium / severe 三档。"""

    def __init__(self, max_steps: int = 12, max_tokens: int = 50000, stall_k: int = 3):
        self.max_steps, self.max_tokens, self.stall_k = max_steps, max_tokens, stall_k
        self.steps = self.tokens = 0
        self.recent_calls: deque[str] = deque(maxlen=6)
        self.recent_obs: deque[str] = deque(maxlen=stall_k)

    @staticmethod
    def _sig(x) -> str:
        return hashlib.md5(str(x).encode()).hexdigest()

    def check(self, tool: str, args, obs, cost: int = 0):
        """返回 None（继续）或 (level, reason)。level ∈ mild / medium / severe。"""
        self.steps += 1
        self.tokens += cost

        # 第一层：硬上限（兜底）
        if self.steps > self.max_steps:
            return ("severe", f"超过最大轮次 {self.max_steps}")
        if self.tokens > self.max_tokens:
            return ("severe", "token 预算超限")

        # 第二层：重复调用（同工具 + 同参数 + 无新信息）
        call_sig = self._sig(f"{tool}:{args}")
        if self.recent_calls.count(call_sig) >= 2:
            return ("mild", "同一工具同参数已连续调用 3 次且无新信息，请换方法或直接给结论")
        self.recent_calls.append(call_sig)

        # 第二层：停滞（连续 k 轮观察相同）
        obs_sig = self._sig(obs)
        self.recent_obs.append(obs_sig)
        if len(self.recent_obs) == self.stall_k and len(set(self.recent_obs)) == 1:
            return ("medium", "连续 k 轮观察结果无变化，压缩上下文后重启")

        return None


def recover(level: str, state: dict) -> str:
    """恢复三档：不改模型，只告诉调用方该怎么做。"""
    if level == "mild":
        state["hint"] = "你已连续 3 次调用同一工具且无新信息，请换方法或直接给结论"
        return "注入提示，继续循环"
    if level == "medium":
        state["compressed"] = True
        return "压缩上下文成摘要，重启循环"
    return "降级为普通问答 / 转人工"


if __name__ == "__main__":
    # ① 重复调用 → mild
    g = LoopGuard()
    r = None
    for i in range(4):
        r = g.check("search", {"q": "天气"}, "北京晴")
        if r:
            print(f"[重复] 第 {i + 1} 轮触发：{r}")
            break
    assert r and r[0] == "mild"

    # ② 参数一直在换但观察不变 → 停滞 → medium
    g2 = LoopGuard()
    r2 = None
    for i in range(3):
        r2 = g2.check("search", {"q": f"页{i}"}, "同一页内容")
        if r2:
            print(f"[停滞] 第 {i + 1} 轮触发：{r2}")
            break
    assert r2 and r2[0] == "medium"

    # ③ 一直有进展 → 不触发，直到超轮次 → severe
    g3 = LoopGuard(max_steps=3)
    r3 = None
    for i in range(5):
        r3 = g3.check("search", {"q": f"新问题{i}"}, f"新结果{i}")
        if r3:
            print(f"[硬上限] 第 {i + 1} 轮触发：{r3}")
            break
    assert r3 and r3[0] == "severe"

    # ④ token 预算 → severe
    g4 = LoopGuard(max_tokens=100)
    print("[预算]", g4.check("calc", "1+1", "2", cost=200))
    assert g4.check("calc", "2+2", "4", cost=200)[0] == "severe"

    # ⑤ 恢复三档
    st: dict = {}
    for lv in ("mild", "medium", "severe"):
        print(f"[恢复 {lv}] {recover(lv, st)}")
    print("\n自测通过：四类检测 + 三档恢复均可触发")
