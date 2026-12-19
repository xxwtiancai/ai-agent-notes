"""
D6 / 03-权限模型 — 最小权限 + 工具授权 + 越权检测
验证：角色权限 ≠ 任务授权。Agent 必须在"角色权限 ∩ 任务所需"的交集里行动；
即便角色有 refund:write，任务只读时也必须拒绝并记为越权尝试（03-权限模型/01、02、03）。
跑法：python deep-dives/D6-安全与权限/code/04_permission_model.py
依赖：仅 Python 标准库
"""
from dataclasses import dataclass, field

# 工具 → 所需 scope 与本任务的最小授权（最小权限 = 只给任务完成所必需的）
ROLE_SCOPES = {
    "support_agent": {"order:read", "customer:read", "refund:write", "ticket:write"},
    "ops_agent": {"metrics:read", "deploy:write", "logs:read"},
}
TOOL_SCOPE = {
    "get_order": "order:read",
    "get_customer": "customer:read",
    "issue_refund": "refund:write",
    "update_ticket": "ticket:write",
    "read_metrics": "metrics:read",
    "deploy_service": "deploy:write",
}
# 任务模板：每个任务声明它实际需要的最小 scope 集合（不是把角色全部权限带进去）
TASK_GRANTS = {
    "查订单": {"order:read", "customer:read"},
    "处理退款": {"order:read", "refund:write"},
    "看监控": {"metrics:read", "logs:read"},
}


@dataclass
class Session:
    principal: str
    role: str
    task: str
    grants: set = field(default_factory=set)
    audit: list = field(default_factory=list)
    closed: bool = False

    def __post_init__(self):
        # 任务授权 = 角色权限 ∩ 任务所需；取交集，角色多的权限不会被带进任务
        self.grants = set(ROLE_SCOPES[self.role]) & set(TASK_GRANTS[self.task])

    def detach(self):
        """任务结束即回收授权并关闭会话，后续调用一律拒。"""
        self.grants.clear()
        self.closed = True


def authorize(session, tool, *, on_behalf_of=None, caller_scope=None):
    """返回 (allowed, code)。caller_scope 用来拦住"工具拿自己的大 token 替 Agent 办事"。"""
    if session.closed:
        session.audit.append((session.task, tool, "-", "deny_session_closed"))
        return False, "session_closed"
    need = TOOL_SCOPE.get(tool)
    if need is None:
        return False, "unknown_tool"
    if caller_scope is not None and need not in caller_scope:
        # 工具侧必须以调用方身份二次校验，防止 confused deputy
        return False, "deputy_scope_exceeded"
    if need in session.grants:
        session.audit.append((session.task, tool, need, "allow"))
        return True, "allow"
    if need in ROLE_SCOPES[session.role]:
        # 角色有但任务没授 → 越权尝试（不是简单无权限）
        session.audit.append((session.task, tool, need, "escalation_attempt"))
        return False, "scope_outside_task_grant"
    session.audit.append((session.task, tool, need, "deny_no_role_scope"))
    return False, "no_role_scope"


if __name__ == "__main__":
    s = Session("agent-a", "support_agent", "查订单")
    assert s.grants == {"order:read", "customer:read"}

    assert authorize(s, "get_order") == (True, "allow")
    assert authorize(s, "get_customer") == (True, "allow")

    # 角色有 refund:write，但本任务只读 → 拒绝，并标记为越权尝试而非普通无权限
    allowed, code = authorize(s, "issue_refund")
    assert (allowed, code) == (False, "scope_outside_task_grant")
    assert s.audit[-1][3] == "escalation_attempt"

    # 角色根本没有的能力 → 普通拒绝
    assert authorize(s, "deploy_service") == (False, "no_role_scope")

    # confused deputy：工具用自己的大 token 绕过调用方权限 → 也必须拦住
    assert authorize(s, "issue_refund", caller_scope={"order:read"}) == (False, "deputy_scope_exceeded")

    # 换成"处理退款"任务：授权取交集后才有 refund:write
    s2 = Session("agent-b", "support_agent", "处理退款")
    assert s2.grants == {"order:read", "refund:write"}
    assert authorize(s2, "issue_refund") == (True, "allow")
    assert authorize(s2, "update_ticket") == (False, "scope_outside_task_grant")  # 有角色权限也无济于事

    # 任务结束 → detach 回收，旧调用全部失效
    s2.detach()
    assert authorize(s2, "issue_refund") == (False, "session_closed")

    assert sum(1 for a in s.audit if a[3] == "escalation_attempt") == 1
    print(f"PASS: 最小权限交集生效；越权尝试 {len(s.audit)} 条审计；交接后授权清零")
