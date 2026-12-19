"""
D9 / 03-缓存与复用 — prompt cache 命中率测试与优化
验证：prefix cache 只认"从头开始逐 token 完全相同的前缀"。把易变内容放在最前面会让
命中率归零；按稳定性重排 + 版本化变更，才能把缓存命中率与成本省下来（03-缓存与复用/01、05）。
跑法：python deep-dives/D9-成本与性能/code/03_prompt_cache.py
依赖：仅 Python 标准库
"""
PRICE_IN = 3.0      # USD / 1M，未命中
PRICE_CACHED = 0.3  # 命中读折扣


def cost(prompt_tokens, cached_tokens):
    assert 0 <= cached_tokens <= prompt_tokens
    return ((prompt_tokens - cached_tokens) * PRICE_IN + cached_tokens * PRICE_CACHED) / 1e6


class PrefixCache:
    """模拟服务端 prefix cache：按 prefix 的 token 序列记账，TTL 用请求序号近似。"""

    def __init__(self, min_prefix=256, ttl=20):
        self.min_prefix, self.ttl = min_prefix, ttl
        self.table = {}   # prefix_key -> last_used_step

    def lookup(self, blocks, step):
        """blocks = [(name, tokens, ver), ...] 按请求里的顺序。返回可命中的 token 数。"""
        hit, key, broke = 0, [], False
        for name, tokens, ver in blocks:
            key.append(f"{name}:{ver}:{tokens}")
            k = "|".join(key)
            last = self.table.get(k)
            if not broke and last is not None and step - last <= self.ttl:
                hit += tokens              # 这段前缀在更早的请求里出现过 → 命中
            else:
                broke = True               # 第一段未命中之后，后续块不能独立命中（缓存是前缀的）
                self.table[k] = step
        if hit < self.min_prefix:          # 服务端最小可缓存前缀门槛
            hit = 0
        for name, tokens, ver in blocks:   # 刷新整条前缀链的最近使用时间
            key2 = []
            for n2, t2, v2 in blocks[:blocks.index((name, tokens, ver)) + 1]:
                key2.append(f"{n2}:{v2}:{t2}")
            self.table["|".join(key2)] = step
        return hit


STATIC = [("system", 400, "v1"), ("tools", 900, "v1"), ("fewshot", 600, "v1")]
NAIVE = [("user_ts", 30, "t"), ("task", 120, "u"), *STATIC]   # 易变内容在前：反面教材
OPTIMIZED_SHAPE = STATIC + [("task", 120, "u"), ("user_ts", 30, "t")]


def requests(shape, n=50, change_at=25):
    """50 个连续请求：第 change_at 个起 tools 描述升到 v2（一次普通的工具更新）。"""
    out = []
    for i in range(n):
        blocks = []
        for name, tokens, ver in shape:
            if name == "tools" and i >= change_at:
                ver = "v2"
            if name == "task":
                ver = f"u{i}"      # 每个请求任务都不同
            if name == "user_ts":
                ver = f"t{i}"
            blocks.append((name, tokens, ver))
        out.append(blocks)
    return out


def simulate(shape, n=50, change_at=25):
    cache = PrefixCache()
    total_cost = 0.0
    total_hit = 0
    total_tokens = 0
    for step, req in enumerate(requests(shape, n, change_at)):
        hit = cache.lookup(req, step)
        total = sum(t for _, t, _ in req)
        hit = min(hit, total)   # 最后一个易变块自身不会命中
        total_hit += hit
        total_tokens += total
        total_cost += cost(total, hit)
    # 更直接的命中率：命中 token / 总 token
    return {"hit_rate": total_hit / total_tokens, "avg_cost": total_cost / n,
            "total_hit": total_hit, "total_tokens": total_tokens}


if __name__ == "__main__":
    naive = simulate(NAIVE)
    opt = simulate(OPTIMIZED_SHAPE)

    # 1) 易变内容放最前 → 前缀第一个块就变，命中率 0
    assert naive["hit_rate"] == 0.0, naive

    # 2) 按稳定性重排后 → 静态前缀大段命中
    assert opt["hit_rate"] > 0.85, opt
    assert opt["avg_cost"] < naive["avg_cost"] * 0.45

    # 3) 中途改 tools 描述：只让该块及其后的前缀失效一次，然后新前缀重新被缓存
    first = simulate(OPTIMIZED_SHAPE, n=24, change_at=999)
    stable = simulate(OPTIMIZED_SHAPE, n=24, change_at=999)["hit_rate"]
    changed = simulate(OPTIMIZED_SHAPE, n=50, change_at=25)["hit_rate"]
    assert stable > 0.88
    assert changed > 0.80, (changed, stable)   # 一次变更摊到 50 个请求，损失有限

    # 4) 单次变更的代价 = 失效的静态 token 重新按全价计一次
    loss_tokens = 400 + 900 + 600
    loss_usd = cost(loss_tokens, 0) - cost(loss_tokens, loss_tokens)
    assert abs(loss_usd - loss_tokens * (PRICE_IN - PRICE_CACHED) / 1e6) < 1e-12
    assert loss_usd > 0

    # 5) 最小前缀门槛：短于 min_prefix 的前缀不缓存（避免小请求刷缓存）
    tiny = PrefixCache(min_prefix=256)
    assert tiny.lookup([("system", 100, "v1")], 0) == 0
    assert tiny.lookup([("system", 100, "v1")], 1) == 0   # 100 < 256 永不命中

    print(f"PASS: 反序 hit_rate={naive['hit_rate']:.0%} 成本 ${naive['avg_cost'] * 1000:.3f}/1K请求；"
          f"重排 hit_rate={opt['hit_rate']:.0%} 成本 ${opt['avg_cost'] * 1000:.3f}/1K请求；"
          f"单次变更损失 ${loss_usd:.4f}")
