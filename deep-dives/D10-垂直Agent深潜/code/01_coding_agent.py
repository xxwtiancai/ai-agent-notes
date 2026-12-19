"""
D10 / 01-编码Agent — 最小编码 Agent：读文件 → 改 → 跑测试 → 自我修复
验证：编码 Agent 的闭环不是"一次改对"，而是"读源码 → 局部替换 → 跑测试 → 看失败输出 → 再改"；
编辑必须限制在工作区内（路径校验），测试必须真跑，不能用模型自述代替（01/03、04、07）。
跑法：python deep-dives/D10-垂直Agent深潜/code/01_coding_agent.py
依赖：仅 Python 标准库（在临时目录建最小仓库并用子进程真跑测试）
"""
import subprocess
import sys
import tempfile
from pathlib import Path

CALC_V1 = ("def add(a, b):\n"
           "    return a - b\n\n\n"
           "def is_even(n):\n"
           "    return n % 2 == 1\n")
TEST_FILE = ("from calc import add, is_even\n"
             "assert add(2, 3) == 5, 'add wrong'\n"
             "assert is_even(4) is True, 'is_even wrong'\n"
             "print('all tests passed')\n")


class CodingAgent:
    def __init__(self, root, max_iters=4):
        self.root = Path(root).resolve()
        self.max_iters = max_iters
        self.steps = []

    def _safe(self, rel):
        p = (self.root / rel).resolve()
        if p != self.root and self.root not in p.parents:
            raise PermissionError(f"路径越界: {rel}")
        return p

    def read(self, rel):
        self.steps.append(("read", rel))
        return self._safe(rel).read_text(encoding="utf-8")

    def replace(self, rel, old, new):
        p = self._safe(rel)
        text = p.read_text(encoding="utf-8")
        if old not in text:
            return False
        p.write_text(text.replace(old, new, 1), encoding="utf-8")
        self.steps.append(("edit", rel, old.splitlines()[0].strip()))
        return True

    def run_tests(self):
        r = subprocess.run([sys.executable, "test_calc.py"], cwd=self.root,
                           capture_output=True, text=True, timeout=10)
        ok = r.returncode == 0
        self.steps.append(("test", "pass" if ok else "fail"))
        return ok, (r.stdout + r.stderr).strip()

    def solve(self, patches):
        """模型策略：看测试结果决定是否继续；每轮读源码后应用下一条补丁。"""
        for i in range(self.max_iters):
            ok, output = self.run_tests()
            if ok:
                return True, i, output
            src = self.read("calc.py")
            assert "return a - b" in src or "n % 2 == 1" in src   # 先读再改，基于真实源码
            rel, old, new = patches[i]
            applied = self.replace(rel, old, new)
            assert applied, f"补丁 #{i} 的锚点未命中: {old!r}"
        ok, output = self.run_tests()
        return ok, self.max_iters, output


if __name__ == "__main__":
    patches = [
        ("calc.py", "return a - b", "return a + b"),           # 第 1 轮修 add
        ("calc.py", "return n % 2 == 1", "return n % 2 == 0"),  # 修完 add 后测试暴露第 2 个 bug
    ]
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "calc.py").write_text(CALC_V1, encoding="utf-8")
        (root / "test_calc.py").write_text(TEST_FILE, encoding="utf-8")
        agent = CodingAgent(root)

        # 1) 初始状态：测试真实失败
        ok0, out0 = agent.run_tests()
        assert ok0 is False and "AssertionError" in out0 and "add wrong" in out0

        # 2) 闭环：需要两轮"改→跑测试"才全绿，证明是自我修复而非一次到位
        ok, iters, out = agent.solve(patches)
        assert ok is True and "all tests passed" in out
        assert iters == 2, iters
        kinds = [s[0] for s in agent.steps]
        assert kinds.count("edit") == 2 and kinds.count("test") >= 3 and kinds.count("read") == 2
        final_src = (root / "calc.py").read_text(encoding="utf-8")
        assert "return a + b" in final_src and "n % 2 == 0" in final_src

        # 3) 路径越界被拦：Agent 不能写工作区外任何文件
        try:
            agent.replace("../escape.txt", "x", "y")
            raise SystemExit("应拒绝越界写入")
        except PermissionError:
            pass
        assert not (root.parent / "escape.txt").exists()

        # 4) 锚点失配不会盲写：replace 返回 False，文件没被破坏
        before = (root / "calc.py").read_text(encoding="utf-8")
        assert agent.replace("calc.py", "不存在的旧代码", "新代码") is False
        assert (root / "calc.py").read_text(encoding="utf-8") == before

        # 5) 补丁用完仍有 bug → 在 max_iters 停止并如实失败（不假装通过）
        (root / "calc.py").write_text(CALC_V1, encoding="utf-8")
        agent2 = CodingAgent(root, max_iters=1)
        ok2, it2, out2 = agent2.solve(patches)
        assert ok2 is False and it2 == 1 and ("is_even wrong" in out2 or "AssertionError" in out2)

        print(f"PASS: 2 轮自我修复 -> 测试全绿；步骤 {len(agent.steps)}（read/edit/test）；"
              f"越界写入被拒；未修复时不谎报成功")
