"""
D2 / 01-04-05 — 死循环三层检测 + 三档恢复
验证：
  1) 步数上限 → severe；2) 同一调用重复 → medium/severe；
  3) 观察无新信息(停滞) → mild→medium→severe 逐次升级
  恢复动作固定：mild=inject_hint（提示换思路）/ medium=replan（重新规划）/ severe=abort（交人工）
跑法：python deep-dives/D2-Harness工程/code/05_loop_guard.py
依赖：标准库
"""
from collections import deque
from dataclasses import dataclass


@dataclass
class Decision:
    level: str          # ok | mild | medium | severe
    action: str         # proceed | inject_hint | replan | abort
    reason: str


def signature(tool: str, args: dict) -> str:
    """把一次调用归一成可比对的签名（参数按键排序）。"""
    return tool + "|" + "|".join(f"{k}={args[k]!r}" for k in sorted(args))


def similarity(a: str, b: str) -> float:
    """字符二元组 Jaccard：中文无需分词也能看出「是不是同一段话」。"""
    def grams(s):
        return {s[i:i + 2] for i in range(max(len(s) - 1, 0))} or {s}
    ga, gb = grams(a), grams(b)
    return len(ga & gb) / max(len(ga | gb), 1)


class LoopGuard:
    def __init__(self, max_steps: int = 8, repeat_limit: int = 3,
                 stall_k: int = 3, stall_sim: float = 0.85):
        self.max_steps = max_steps
        self.repeat_limit = repeat_limit
        self.stall_k = stall_k
        self.stall_sim = stall_sim
        self.step = 0
        self.sigs = deque(maxlen=6)
        self.obs = deque(maxlen=stall_k)
        self.stall_hits = 0

    def check(self, tool: str, args: dict, obs: str) -> Decision:
        self.step += 1
        if self.step > self.max_steps:
            return Decision("severe", "abort", f"超过步数上限 {self.max_steps}")

        sig = signature(tool, args)
        self.sigs.append(sig)
        n = sum(1 for x in self.sigs if x == sig)
        if n >= self.repeat_limit + 1:
            return Decision("severe", "abort", f"同一调用重复 {n} 次，无新信息")
        if n >= self.repeat_limit:
            return Decision("medium", "replan", f"同一调用重复 {n} 次，应换路径")

        self.obs.append(obs)
        if len(self.obs) == self.stall_k:
            items = list(self.obs)
            pairs = list(zip(items[:-1], items[1:]))
            if all(similarity(a, b) >= self.stall_sim for a, b in pairs):
                self.stall_hits += 1
                if self.stall_hits >= 3:
                    return Decision("severe", "abort", "连续停滞 3 次，交人工")
                if self.stall_hits == 2:
                    return Decision("medium", "replan", "连续停滞 2 次，重规划")
                return Decision("mild", "inject_hint", "观察高度相似，注入提示换思路")
            self.stall_hits = 0
        return Decision("ok", "proceed", "")


if __name__ == "__main__":
    # ① 正常：每次调用不同、观察不同
    g = LoopGuard(max_steps=10)
    seq = [("search", {"q": "A"}, "找到 3 条关于向量检索的资料"),
           ("fetch", {"url": "u1"}, "文章讲 BM25 与向量融合"),
           ("calc", {"expr": "1+1"}, "结果是 2"),
           ("finish", {"ans": "x"}, "任务完成")]
    levels = [g.check(t, a, o).level for t, a, o in seq]
    assert levels == ["ok", "ok", "ok", "ok"], levels

    # ② 重复调用：第 3 次 medium→replan，第 4 次 severe→abort
    g = LoopGuard(repeat_limit=3)
    got = [g.check("search", {"q": "same"}, f"不同结果 {i}") for i in range(4)]
    assert [d.level for d in got] == ["ok", "ok", "medium", "severe"], got
    assert got[2].action == "replan" and got[3].action == "abort"

    # ③ 停滞：不同调用，但观察几乎一样（换汤不换药）
    g = LoopGuard(stall_k=3, stall_sim=0.8)
    obs = "错误：连接超时，请稍后重试，错误码 504，服务暂时不可用"
    acts = []
    for i in range(5):
        d = g.check("fetch", {"id": i}, obs + "。")
        acts.append((d.level, d.action))
    assert acts[0] == ("ok", "proceed")
    assert [a[1] for a in acts[2:]] == ["inject_hint", "replan", "abort"], acts
    assert acts[2] == ("mild", "inject_hint") and acts[3] == ("medium", "replan")

    # ④ 步数上限：每次唯一调用，超过 max_steps 立刻 abort
    g = LoopGuard(max_steps=3)
    obs4 = ["北京今天晴 25 度", "订单已发货 物流单号 SF123", "GPU 显存占用 92%", "用户登录成功"]
    out = [g.check("t", {"i": i}, obs4[i]).level for i in range(4)]
    assert out == ["ok", "ok", "ok", "severe"], out

    print("正常序列:", levels)
    print("重复调用:", [(d.level, d.action) for d in got])
    print("停滞升级:", acts[2:5])
    print("步数上限:", out)
    print("结论：三层检测(步数/重复/停滞) × 三档恢复(inject_hint/replan/abort) 自测通过")
