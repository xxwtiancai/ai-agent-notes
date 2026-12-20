#!/usr/bin/env python3
"""
scripts/industry_refresh.py — industry 层季度刷新清单生成器

扫描 industry/ 卡片里的：数据日期口径标记（2026-12-18）、未勾选的刷新类 TODO，
生成 industry/REFRESH-checklist.md：每个赛道要回哪些官方来源复核什么。

用法：
  python3 scripts/industry_refresh.py            # 写 industry/REFRESH-checklist.md
  python3 scripts/industry_refresh.py --check    # 只打印统计
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_DATE = "2026-12-18"
REFRESH_KW = ("价格", "计费", "限额", "许可证", "LICENSE", "状态", "归档", "收购", "并购", "版本", "官方", "刷新", "2026")


def main():
    cards = sorted(p for p in glob.glob(os.path.join(ROOT, "industry/*/0*.md")))
    tracks = {}
    for p in cards:
        track = os.path.basename(os.path.dirname(p))
        s = open(p, encoding="utf-8").read()
        dates = len(re.findall(BASE_DATE, s))
        todos = []
        m = re.search(r"## 待补 TODO[^\n]*\n(.*?)(?=\n## |\Z)", s, re.S)
        if m:
            for line in m.group(1).splitlines():
                if line.strip().startswith("- [ ]"):
                    t = line.strip()[6:].strip()
                    if any(k in t for k in REFRESH_KW):
                        todos.append(t)
        d = tracks.setdefault(track, {"cards": [], "date_marks": 0, "todos": []})
        d["cards"].append(os.path.basename(p))
        d["date_marks"] += dates
        d["todos"] += [(os.path.basename(p), t) for t in todos]

    total_todos = sum(len(v["todos"]) for v in tracks.values())
    print(f"tracks={len(tracks)} cards={len(cards)} date_marks={sum(v['date_marks'] for v in tracks.values())} refresh_todos={total_todos}")
    if "--check" in sys.argv:
        return

    lines = ["# industry · 季度刷新清单（自动生成）", "",
             "> 由 `scripts/industry_refresh.py` 从 industry 卡片扫描生成。**不要手改本文件**；改卡片后重跑脚本。",
             f"> 当前基线：项目/价格/状态数据日期 **{BASE_DATE}**；建议每季度（或重大并购/归档发生时）按本清单逐赛道复核。",
             "> 规则：价格/限额/条款 → 各厂商官网与定价页（记录访问日期）；仓库状态/许可证 → GitHub API 与仓库 LICENSE 文件。", "",
             f"共 {len(tracks)} 个赛道、{len(cards)} 张卡；基线日期出现 {sum(v['date_marks'] for v in tracks.values())} 次；刷新类 TODO {total_todos} 条。", ""]
    for track in sorted(tracks):
        v = tracks[track]
        lines.append(f"## {track}")
        lines.append(f"- 卡片：{'、'.join(v['cards'])}；基线日期标记 {v['date_marks']} 处")
        if v["todos"]:
            for card, t in v["todos"]:
                lines.append(f"- [ ] {t}（{card}）")
        else:
            lines.append("- [ ] 复核卡片内价格/许可证/项目状态；无待补条目时确认数据日期口径未过期")
        lines.append("")
    out = os.path.join(ROOT, "industry", "REFRESH-checklist.md")
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("已写入", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main()
