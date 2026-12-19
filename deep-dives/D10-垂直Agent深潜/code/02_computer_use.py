"""
D10 / 02-浏览器与计算机使用 — 截图 → 动作 → 观察 的最小循环
验证：计算机使用 Agent 每一步只有"看屏幕→选元素→执行动作→再看屏幕确认"；坐标/
时序抖动会造成点击落空，循环必须靠重截图与结果校验恢复，且有步数上限（02/02、03、04）。
跑法：python deep-dives/D10-垂直Agent深潜/code/02_computer_use.py
依赖：仅 Python 标准库
"""

PAGES = {
    "login": [{"id": "email", "text": "邮箱输入框", "box": (10, 20, 120, 28), "action": "type:alice@example.com"},
              {"id": "login_btn", "text": "登录", "box": (10, 60, 80, 28), "action": "goto:inbox"}],
    "inbox": [{"id": "order_1", "text": "查看订单 A1001", "box": (10, 30, 160, 28), "action": "goto:done"},
              {"id": "logout", "text": "退出登录", "box": (10, 90, 80, 28), "action": "goto:login"}],
    "done": [{"id": "title", "text": "订单详情 A1001", "box": (10, 30, 160, 28), "action": "noop"}],
}
GOAL_PAGE = "done"
MAX_STEPS = 6


class ScreenEnv:
    def __init__(self, jitter=0):
        self.page = "login"
        self.jitter = jitter        # 像素偏移：模拟定位/缩放误差导致点空
        self.actions = []

    def screenshot(self):
        return {"page": self.page, "elements": [dict(e) for e in PAGES[self.page]]}

    def _hit(self, x, y):
        for e in PAGES[self.page]:
            bx, by, bw, bh = e["box"]
            if bx <= x <= bx + bw and by <= y <= by + bh:
                return e
        return None

    def click_center(self, elem, jitter=True):
        bx, by, bw, bh = elem["box"]
        j = self.jitter if jitter else 0
        x, y = bx + bw // 2 + j, by + bh // 2 + (j // 2)
        hit = self._hit(x, y)
        self.actions.append(("click", (x, y), hit["id"] if hit else None))
        if hit is None:
            return False, "miss"               # 点空了：页面无变化
        act = hit["action"]
        if act.startswith("goto:"):
            self.page = act.split(":", 1)[1]
        return True, act


class ComputerAgent:
    def __init__(self, env, goal, max_steps=MAX_STEPS):
        self.env, self.goal, self.max_steps = env, goal, max_steps
        self.steps = []
        self.locate_failures = 0

    def run(self):
        done_before = None
        for step in range(1, self.max_steps + 1):
            shot = self.env.screenshot()
            if shot["page"] == self.goal:
                return {"ok": True, "steps": step - 1, "locate_failures": self.locate_failures}
            page = shot["page"]
            # 按页面阶段选目标元素（真实系统由 VLM 从截图选；这里确定性模拟它的选择）
            if page == "login":
                want = next(e for e in shot["elements"] if e["id"] == "login_btn")
            elif page == "inbox":
                want = next(e for e in shot["elements"] if e["id"] == "order_1")
            else:
                want = shot["elements"][0]
            ok, detail = self.env.click_center(want, jitter=True)
            self.steps.append((step, page, want["id"], "ok" if ok else "miss"))
            if not ok:
                self.locate_failures += 1
                # 恢复：不重试同一坐标，而是重新截图核对元素位置，下一轮再点
                continue
        return {"ok": self.env.page == self.goal, "steps": self.max_steps,
                "locate_failures": self.locate_failures}


if __name__ == "__main__":
    # 1) 无抖动：2 步到达目标页（登录 → 查看订单）
    env = ScreenEnv(jitter=0)
    r = ComputerAgent(env, GOAL_PAGE).run()
    assert r["ok"] and r["steps"] == 2 and r["locate_failures"] == 0
    assert [a[2] for a in env.actions] == ["login_btn", "order_1"]

    # 2) 有抖动（偏移 60px 点空）：每次点击都落空 → 循环不会假报成功，
    #    在 max_steps 截停并如实报告未完成（不无限循环、不谎报）
    env3 = ScreenEnv(jitter=60)
    r3 = ComputerAgent(env3, GOAL_PAGE).run()
    assert r3["ok"] is False and r3["steps"] == MAX_STEPS
    assert len(env3.actions) == MAX_STEPS and all(a[2] is None for a in env3.actions), env3.actions

    # 3) 环境在第二次点击时校准掉抖动 → 点空 1 次后恢复，3 步到达目标页（抖动在第二次观察时被校准掉）→ 恢复成功
    class CalibratingEnv(ScreenEnv):
        def click_center(self, elem, jitter=True):
            self.calls = getattr(self, "calls", 0) + 1
            return super().click_center(elem, jitter=self.calls == 1)   # 仅第 1 次点空

    env4 = CalibratingEnv(jitter=60)
    r4 = ComputerAgent(env4, GOAL_PAGE).run()
    assert r4["ok"] and r4["locate_failures"] == 1 and r4["steps"] == 3, r4
    assert env4.page == "done"

    print(f"PASS: 无抖动 2 步到达；校准后 1 次点空恢复、共 3 步；持续抖动被 {MAX_STEPS} 步上限截停；"
          f"动作序列 {[(a[1], a[2]) for a in env4.actions]}")
