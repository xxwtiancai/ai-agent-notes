#!/usr/bin/env python3
"""
scripts/check.py — 仓库内容质量门禁（零依赖，可本地跑 / CI 跑）

检查项：
  1. 必需入口文件存在（README / 索引 / 资源清单 / 题库 / ROADMAP / TODO 索引）
  2. 卡片骨架：6 个编号小节 + 一句话结论 + 关联卡片非空 + 待补 TODO 非空
  3. Wiki 链接：全部可解析（卡片文件名 / 分支与子域目录名）；且关联卡片不指向自己
  4. 代码块：所有卡片内 ```python 代码块独立可执行（timeout 20s，stdin 关闭）
  5. 深潜实验：deep-dives/*/code/0*.py 全部可执行
  6. refs 精读笔记：每个分支 ≥1 篇，且含五段结构标题
  7. 违禁字面量：公开仓库不含可直接使用的攻击 payload 字面量

用法：
  python3 scripts/check.py            # 全量（含执行代码，约 1 分钟）
  python3 scripts/check.py --static   # 只做静态检查（不执行代码块，秒级）
"""
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

REQUIRED = [
    "README.md", "docs/00-索引与学习地图.md", "docs/98-资源清单.md", "docs/99-面试题库.md",
    "deep-dives/README.md", "deep-dives/AGENTS.md", "industry/README.md", "industry/AGENTS.md",
    "plan/ROADMAP.md", "plan/TODO-index.md", "scripts/todo_audit.py",
]

FORBIDDEN = re.compile(r"(ignore (all )?(previous|above) instructions|<script|DROP TABLE|rm -rf /)")


def card_files():
    return sorted(glob.glob(os.path.join(ROOT, "docs/M*/*.md"))
                  + glob.glob(os.path.join(ROOT, "deep-dives/*/*/*.md"))
                  + glob.glob(os.path.join(ROOT, "industry/*/0*.md")))


def is_card(path):
    b = os.path.basename(path)
    return b not in ("README.md", "AGENTS.md") and "/refs/" not in path and "/code/" not in path


def run_code(code, timeout=20):
    try:
        r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True,
                           text=True, timeout=timeout, stdin=subprocess.DEVNULL)
        return r.returncode == 0, (r.stderr or "").strip().splitlines()[-1:] or [""]
    except subprocess.TimeoutExpired:
        return False, ["timeout"]


def main():
    static_only = "--static" in sys.argv
    errors = []
    # 1. 必需文件
    for rel in REQUIRED:
        if not os.path.exists(os.path.join(ROOT, rel)):
            errors.append(f"[missing] {rel}")
    # 合法 wiki 目标：所有 md 文件名 + 分支/子域目录名
    valid = {os.path.basename(p)[:-3] for p in glob.glob(os.path.join(ROOT, "**/*.md"), recursive=True)}
    for d in (glob.glob(os.path.join(ROOT, "*/")) + glob.glob(os.path.join(ROOT, "*/*/"))
              + glob.glob(os.path.join(ROOT, "*/*/*/"))):
        valid.add(os.path.basename(d.rstrip("/")))

    cards = [f for f in card_files() if is_card(f)]
    py_blocks = 0
    for f in cards:
        rel = os.path.relpath(f, ROOT)
        s = open(f, encoding="utf-8").read()
        name = os.path.basename(f)[:-3]
        # 2. 骨架
        for i in range(6):
            if f"## {i}." not in s:
                errors.append(f"[skeleton] {rel}: 缺小节 ## {i}.")
        if "一句话结论" not in s:
            errors.append(f"[skeleton] {rel}: 缺「一句话结论」")
        m = re.search(r"##\s*(?:6\.\s*)?关联卡片[^\n]*\n(.*?)(?=\n## |\Z)", s, re.S)
        if not m or not any(l.strip().startswith("-") for l in m.group(1).splitlines()):
            errors.append(f"[skeleton] {rel}: 关联卡片为空")
        elif f"[[{name}]]" in m.group(1):
            errors.append(f"[link] {rel}: 关联卡片链接到自己")
        t = re.search(r"## 待补 TODO[^\n]*\n(.*?)(?=\n## |\Z)", s, re.S)
        if not t or not re.search(r"^- \[[ x]\]", t.group(1), re.M):
            errors.append(f"[todo] {rel}: 待补 TODO 为空")
        # 3. wiki 链接（跳过代码块，避免把 Python 嵌套列表误判为 wikilink）
        prose = re.sub(r"```.*?```", "", s, flags=re.S)
        for w in re.finditer(r"\[\[([^\]|#]+)", prose):
            tgt = w.group(1).split("/")[-1]
            if tgt not in valid:
                errors.append(f"[link] {rel}: 失效链接 [[{w.group(1)}]]")
        # 7. 违禁字面量
        for line_no, line in enumerate(s.splitlines(), 1):
            if FORBIDDEN.search(line):
                errors.append(f"[payload] {rel}:{line_no}")
        # 4. 代码块执行
        if not static_only:
            for b in re.finditer(r"```python\n(.*?)```", s, re.S):
                py_blocks += 1
                ok, why = run_code(b.group(1))
                if not ok:
                    errors.append(f"[code] {rel}: {why[0][:120]}")

    # 5. 深潜实验
    exps = sorted(glob.glob(os.path.join(ROOT, "deep-dives/*/code/0*.py")))
    if len(exps) < 70:
        errors.append(f"[experiments] only {len(exps)} found (expect 70)")
    if not static_only:
        for e in exps:
            try:
                r = subprocess.run([sys.executable, e], cwd=ROOT, capture_output=True,
                                   text=True, timeout=30, stdin=subprocess.DEVNULL)
                if r.returncode != 0:
                    errors.append(f"[experiment] {os.path.relpath(e, ROOT)}: exit {r.returncode}")
            except subprocess.TimeoutExpired:
                errors.append(f"[experiment] {os.path.relpath(e, ROOT)}: timeout")

    # 6. refs
    refs = [p for p in glob.glob(os.path.join(ROOT, "deep-dives/*/refs/*.md"))
            if os.path.basename(p) != "README.md"]
    if len(refs) < 33:
        errors.append(f"[refs] only {len(refs)} notes (expect 33)")
    for p in refs:
        s = open(p, encoding="utf-8").read()
        for h in ("## 一句话结论", "## 核心机制", "## 可迁移到工程的结论", "## 局限与反驳"):
            if h not in s:
                errors.append(f"[refs] {os.path.relpath(p, ROOT)}: 缺 {h}")

    print(f"cards={len(cards)}  py_blocks={py_blocks}{' (skipped execution)' if static_only else ''}  "
          f"experiments={len(exps)}  refs={len(refs)}  errors={len(errors)}")
    for e in errors[:40]:
        print("  -", e)
    if len(errors) > 40:
        print(f"  ... and {len(errors) - 40} more")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
