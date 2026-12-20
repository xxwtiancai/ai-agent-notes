#!/usr/bin/env python3
"""
scripts/todo_audit.py — 卡片 `待补 TODO` 盘点与分类（只读卡片，生成索引文件）

用法：
  python3 scripts/todo_audit.py            # 打印统计并重写 plan/TODO-index.md
  python3 scripts/todo_audit.py --check    # 只打印统计，不写文件

分类顺序敏感：先命中「引用与核实 / 参数与口径 / 行业与时事」，再命中「模板与代码 /
图表与清单 / 案例与叙事」，其余归「其他」。
"""
import glob
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "plan", "TODO-index.md")

CATS = [
    ("引用与核实", ["核实", "出处", "来源", "原文", "论文", "arXiv", "引用", "规范", "标准", "法规", "条款", "编号"]),
    ("参数与口径", ["阈值", "口径", "基线", "默认值", "取值", "权重", "样本量", "公式", "标定", "经验值", "范围", "比例", "量级", "依据"]),
    ("行业与时事", ["价格", "计费", "限额", "许可证", "LICENSE", "并购", "收购", "归档", "报价", "席位", "榜单", "市场", "厂商", "条款"]),
    ("模板与代码", ["模板", "代码", "脚本", "伪代码", "示例", "可运行", "自测", "字段", "格式", "配置", "Prompt", "提示词"]),
    ("图表与清单", ["表", "图", "矩阵", "清单", "对照", "对比", "流程", "Schema", "分类"]),
    ("案例与叙事", ["案例", "复盘", "故事", "场景", "产品", "实践", "面试"]),
]
PRIORITY = {"引用与核实": "P0", "参数与口径": "P0", "行业与时事": "P0",
            "模板与代码": "P1", "图表与清单": "P1", "案例与叙事": "P2", "其他": "P2"}


def classify(text):
    for name, kws in CATS:
        if any(k in text for k in kws):
            return name
    return "其他"


def collect():
    files = sorted(glob.glob(os.path.join(ROOT, "docs/M*/*.md"))
                   + glob.glob(os.path.join(ROOT, "deep-dives/*/*/*.md"))
                   + glob.glob(os.path.join(ROOT, "industry/*/0*.md")))
    items = []
    for f in files:
        b = os.path.basename(f)
        if b in ("README.md", "AGENTS.md") or "/refs/" in f or "/code/" in f:
            continue
        layer = os.path.relpath(f, ROOT).split(os.sep)[0]
        s = open(f, encoding="utf-8").read()
        in_sec = False
        for line in s.splitlines():
            if line.startswith("## 待补 TODO"):
                in_sec = True
                continue
            if in_sec and line.startswith("## "):
                in_sec = False
            if in_sec and line.strip().startswith("- [ ]"):
                t = line.strip()[6:].strip()
                items.append({"layer": layer, "file": os.path.relpath(f, ROOT),
                              "card": b[:-3], "text": t, "cat": classify(t)})
    return items


def main():
    items = collect()
    cats = Counter(i["cat"] for i in items)
    layers = Counter(i["layer"] for i in items)
    branches = Counter(i["file"].split(os.sep)[1] if i["layer"] == "deep-dives" else i["layer"] for i in items)
    cards = len({i["file"] for i in items})

    print(f"待补 TODO 合计 {len(items)} 条，分布在 {cards} 张卡")
    print("按层：", dict(layers))
    print("按分类：", {k: cats[k] for k, _ in CATS + [("其他", [])]})
    print("按分支 Top：", branches.most_common(12))
    if "--check" in sys.argv:
        return

    lines = ["# 待补 TODO 索引（自动生成）", "",
             "> 由 `scripts/todo_audit.py` 从各卡 `## 待补 TODO` 区汇总，**不要手改本文件**；改卡片后重跑脚本即可。",
             "> 生成日期：2026-12-20。分类为按关键词的粗分，优先级建议见 [ROADMAP.md](ROADMAP.md)。", "",
             f"合计 **{len(items)}** 条，覆盖 **{cards}** 张卡。", "",
             "| 分类 | 条数 | 建议优先级 | 含义 |", "|---|---|---|---|",
             "| 引用与核实 | %d | P0 | 补出处/核对原文/标版本 |" % cats["引用与核实"],
             "| 参数与口径 | %d | P0 | 阈值/默认值/样本量等自研口径或实测 |" % cats["参数与口径"],
             "| 行业与时事 | %d | P0 | 价格/许可证/项目状态等易变事实 |" % cats["行业与时事"],
             "| 模板与代码 | %d | P1 | 补示例/模板/字段/提示词 |" % cats["模板与代码"],
             "| 图表与清单 | %d | P1 | 补表/图/矩阵/清单 |" % cats["图表与清单"],
             "| 案例与叙事 | %d | P2 | 补案例/复盘/面试话术 |" % cats["案例与叙事"],
             "| 其他 | %d | P2 | 概念延伸与零散补充 |" % cats["其他"], ""]
    grouped = defaultdict(list)
    for it in items:
        grouped[it["layer"]].append(it)
    for layer in ("docs", "deep-dives", "industry"):
        if layer not in grouped:
            continue
        lines += [f"## {layer}（{len(grouped[layer])} 条）", ""]
        for it in sorted(grouped[layer], key=lambda x: (x["cat"], x["file"])):
            arc = os.path.relpath(it["file"], "plan").replace(os.sep, "/")
            lines.append(f"- [ ] [{it['card']}]({arc}) —— {it['text']} 〔{it['cat']}·{PRIORITY[it['cat']]}〕")
        lines.append("")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("已写入", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
