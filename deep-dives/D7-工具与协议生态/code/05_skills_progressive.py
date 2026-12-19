"""
D7 / 04-Skills系统设计 — 渐进式披露实现 + token 节省量化
验证：40 个技能若把完整正文全量前置，每轮都要重发 32000 token；渐进式披露只常驻"一行索引"，
命中后才加载正文，token 省到零头；而索引里的"一行描述"就是路由准确率的关键（04/02、03、05）。
跑法：python deep-dives/D7-工具与协议生态/code/05_skills_progressive.py
依赖：仅 Python 标准库
"""
import math
import random

TOPICS = ["退款审批", "发票开具", "差旅预订", "合同审阅", "数据导出", "客户回访", "库存盘点", "权限申请",
          "报表生成", "日志排查", "价格调整", "供应商准入", "工单升级", "密钥轮换", "容量评估", "回滚演练"]
ACTS = ["标准流程", "异常处理", "审批加速", "批量操作"]
BODY_TOKENS = 800
N_TASKS = 24


def tokens(text):
    return math.ceil(len(text) / 4)


SKILLS = []
for i, topic in enumerate(TOPICS):
    for j, act in enumerate(ACTS):
        SKILLS.append({"name": f"skill-{i * len(ACTS) + j:02d}", "topic": topic, "action": act,
                       "one_liner": f"当用户需要处理「{topic}」的{act}时使用：覆盖输入检查、步骤与验收标准。",
                       "body": f"## {topic}·{act}\n" + ("步骤与注意事项。" * (BODY_TOKENS // 2))})
assert len(SKILLS) == 64


def index_tokens(skills):
    return sum(tokens(s["name"] + s["one_liner"]) for s in skills)


def route(task, skills, use_desc=True):
    """路由：按关键词重合度打分，返回 top3（分数高者优先，保持稳定）。"""
    scored = []
    for s in skills:
        text = s["name"] if not use_desc else s["name"] + s["one_liner"]
        score = sum(1 for kw in (s["topic"], s["action"]) if kw in text and kw in task)
        scored.append((score, s["name"], s))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [x[2] for x in scored[:3]]


def run(use_desc=True, progressive=True, seed=5):
    rng = random.Random(seed)
    idx_tok = index_tokens(SKILLS) if use_desc else sum(tokens(s["name"]) for s in SKILLS)
    full_bodies = sum(tokens(s["body"]) for s in SKILLS)
    total_tok, ok, loaded = 0, 0, 0
    for _ in range(N_TASKS):
        s = rng.choice(SKILLS)
        task = f"请按{ s['topic']} 的{ s['action']}流程处理这个请求"
        top3 = route(task, SKILLS, use_desc=use_desc)
        if progressive:
            total_tok += idx_tok
            if s in top3:
                if top3[0] is s:
                    total_tok += tokens(s["body"]) + 40      # 加载命中的正文 + 激活开销
                    ok += 1
                    loaded += 1
                else:
                    total_tok += tokens(top3[0]["body"])       # 选错→加载了错的（浪费）
        else:
            total_tok += idx_tok + full_bodies               # 全量前置：每轮都带全部正文
            if s in top3:
                ok += 1
    return {"tokens": total_tok, "avg": total_tok / N_TASKS, "acc": ok / N_TASKS, "loaded": loaded}


if __name__ == "__main__":
    prog = run(progressive=True)
    full = run(progressive=False)
    no_desc = run(use_desc=False)

    # 1) 渐进式披露把每轮 token 打到全量前置的 5% 以内
    assert prog["avg"] < full["avg"] * 0.05, (prog, full)
    assert prog["acc"] >= 0.79                       # top3 召回下的成功率
    assert prog["loaded"] <= N_TASKS

    # 2) 只有正文被加载时才付费：每个任务至多加载 1 个正文
    idx_tok = index_tokens(SKILLS)
    assert prog["tokens"] <= N_TASKS * (idx_tok + BODY_TOKENS + 60)
    assert full["avg"] > 20 * (idx_tok + BODY_TOKENS)

    # 3) 一行描述决定路由：去掉描述后只靠 skill-xx 名字几乎匹配不上任务
    assert no_desc["acc"] < 0.20, no_desc
    assert no_desc["acc"] < prog["acc"] - 0.6

    # 4) 规模效应：技能数翻倍时，渐进式常驻索引线性增长但仍远小于全量正文
    doubled = SKILLS + [dict(s, name=s["name"] + "-b", topic=s["topic"] + "（扩展）") for s in SKILLS]
    assert index_tokens(doubled) < 2 * sum(tokens(s["body"]) for s in SKILLS)
    assert index_tokens(doubled) / sum(tokens(s["body"]) for s in doubled) < 0.03

    print(f"PASS: 渐进式 {prog['avg']:.0f} tok/任务 准确率 {prog['acc']:.0%}；全量前置 {full['avg']:.0f} tok；"
          f"去掉索引描述后准确率 {no_desc['acc']:.0%}；索引 {idx_tok} tok vs 正文 {sum(tokens(s['body']) for s in SKILLS)} tok")
