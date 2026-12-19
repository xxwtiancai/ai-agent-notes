"""
D8 / 04-隔离 — 上下文 / 权限 / 存储三层隔离
验证：多 Agent 退化成单 Agent 的根因是"共享"：共享上下文会互相污染，权限直接继承会放大，
共享存储会串读写。隔离后三层各自独立，协作只通过显式产物传递，权限子集收敛（04/01、02、04、05）。
跑法：python deep-dives/D8-多智能体系统/code/04_isolation.py
依赖：仅 Python 标准库
"""


class SharedWorkspace:
    """反面教材：所有 Agent 共用一份上下文、权限、存储。"""
    def __init__(self):
        self.ctx, self.scopes, self.store = {"scratch": [], "messages": []}, {"order:read", "order:write", "refund:write"}, {}

    def worker(self, name):
        return {"ctx": self.ctx, "scopes": self.scopes, "store": self.store}


class IsolatedWorkspace:
    """隔离实现：每个 Agent 独立上下文/存储；权限 = 父权限 ∩ 任务所需。"""
    def __init__(self, parent_scopes):
        self.parent = set(parent_scopes)
        self.workers = {}
        self.artifacts = {}

    def spawn(self, name, need_scopes):
        need = set(need_scopes)
        granted = self.parent & need                      # 交集：只会更小，绝不更大
        self.workers[name] = {"ctx": {"scratch": [], "messages": []}, "scopes": granted,
                              "store": {}, "denied": []}
        return self.workers[name]

    def call(self, name, scope, tool):
        w = self.workers[name]
        if scope not in w["scopes"]:
            w["denied"].append((tool, scope))
            return False
        return True

    def write(self, name, key, value):
        self.workers[name]["store"][key] = value

    def read(self, name, key):
        return self.workers[name]["store"].get(key)       # 只读自己命名空间

    def handoff(self, src, dst, key):
        """跨 Agent 只能传显式产物：写进 artifacts，接收方按 id 取。"""
        aid = f"art:{dst}:{key}"
        self.artifacts[aid] = {"from": src, "value": self.workers[src]["store"][key]}
        self.workers[dst]["ctx"]["messages"].append({"artifact": aid})
        return aid


if __name__ == "__main__":
    # 1) 共享模式：上下文 / 权限 / 存储三层全部互相可见（这是三个真实的泄漏）
    shared = SharedWorkspace()
    a, b = shared.worker("a"), shared.worker("b")
    a["ctx"]["scratch"].append("草稿：给大客户的 40% 折扣")
    a["store"]["draft_price"] = 60
    leaks = {
        "context": any("40% 折扣" in m for m in b["ctx"]["scratch"]),
        "permission": "refund:write" in b["scopes"],
        "storage": b["store"].get("draft_price") == 60,
    }
    assert all(leaks.values()), leaks
    assert sum(leaks.values()) == 3

    # 2) 隔离模式：A 的草稿与存储对 B 不可见；B 尝试读 A 的 key 拿到 None
    iso = IsolatedWorkspace({"order:read", "order:write", "refund:write", "user:admin"})
    wa = iso.spawn("research", {"order:read", "search:read"})
    wb = iso.spawn("writing", {"order:read", "write:note", "refund:write"})
    iso.write("research", "draft", 60)
    wa["ctx"]["scratch"].append("草稿：40% 折扣")
    assert wb["ctx"]["scratch"] == []
    assert iso.read("writing", "draft") is None
    assert iso.read("research", "draft") == 60

    # 3) 权限收敛：子权限 = 父权限 ∩ 任务所需 → research 拿不到 user:admin 也拿不到 refund:write
    assert wa["scopes"] == {"order:read"}
    assert wb["scopes"] == {"order:read", "refund:write"}          # 父有且需要
    assert "user:admin" not in wa["scopes"] and "refund:write" not in wa["scopes"]
    assert wa["scopes"] <= iso.parent and wb["scopes"] <= iso.parent
    # 越界调用被拒（即便父权限里有 refund:write）
    assert iso.call("research", "refund:write", "issue_refund") is False
    assert wa["denied"] == [("issue_refund", "refund:write")]

    # 4) 协作只走显式产物：writing 通过消息里的 artifact id 取到 research 的草稿
    aid = iso.handoff("research", "writing", "draft")
    assert iso.workers["writing"]["ctx"]["messages"][-1] == {"artifact": aid}
    assert iso.artifacts[aid]["value"] == 60 and iso.artifacts[aid]["from"] == "research"
    assert len(iso.artifacts) == 1 and iso.workers["writing"]["ctx"]["scratch"] == []

    # 5) 反向校验：需求超出父权限时子权限不会"凭空多出来"
    wc = iso.spawn("admin_bot", {"deploy:write", "user:admin"})
    assert wc["scopes"] == {"user:admin"} and "deploy:write" not in wc["scopes"]
    assert iso.call("admin_bot", "deploy:write", "deploy") is False

    print(f"PASS: 共享模式 3/3 泄漏；隔离模式上下文/存储/权限零泄漏；"
          f"产物显式交接 {aid}；越界拒绝 {wa['denied']}")
