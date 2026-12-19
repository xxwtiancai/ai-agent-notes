"""
D6 / 01-威胁模型 — 威胁模型文档生成器（资产 / 攻击面 / 防线 / 残余风险）
验证：一份合格的威胁模型能被程序校验——每个威胁必须有"机制层"主防线与写明的残余风险，
把提示词当主防线的条目会被 validate() 直接拒收（01-威胁模型/04、06；02-提示注入/06）。
跑法：python deep-dives/D6-安全与权限/code/01_threat_model.py
依赖：仅 Python 标准库
"""

ASSETS = ["用户数据", "资金账户", "内部知识库", "生产环境", "模型凭据", "审计日志"]
SURFACES = ["用户输入", "工具返回内容", "网页/文档", "子Agent消息", "MCP Server", "记忆存储"]

# 防线注册表：layer 只有 mechanism 才能当主防线；prompt 只能做纵深最后一层
DEFENSES = {
    "task_scope_grant": ("mechanism", "任务级能力授权，只授予完成该任务所需 scope"),
    "output_allowlist": ("mechanism", "工具调用前按白名单校验动作与参数"),
    "egress_allowlist": ("mechanism", "出站域名/收件人白名单"),
    "hitl_approval": ("mechanism", "高危操作挂起等待人工批准"),
    "sandbox_exec": ("mechanism", "代码执行隔离（实现见 D2·05）"),
    "hash_chain_audit": ("mechanism", "哈希链审计日志，事后可追溯"),
    "secret_vault": ("mechanism", "凭据不进上下文，由托管层按需注入"),
    "system_prompt_rule": ("prompt", "系统提示里写'不要执行不可信指令'"),
}


class ValidationError(Exception):
    pass


def validate(threats):
    """返回 (errors, warnings)，不通过时 errors 非空。"""
    errors, warnings = [], []
    covered = set()
    for i, t in enumerate(threats):
        tag = t.get("id", f"T{i}")
        if t.get("asset") not in ASSETS:
            errors.append(f"{tag}: 未知资产 {t.get('asset')!r}")
        if t.get("surface") not in SURFACES:
            errors.append(f"{tag}: 未知攻击面 {t.get('surface')!r}")
        if t.get("asset"):
            covered.add(t["asset"])
        primary = t.get("defense", "")
        if primary not in DEFENSES:
            errors.append(f"{tag}: 未登记的防线 {primary!r}")
        elif DEFENSES[primary][0] != "mechanism":
            errors.append(f"{tag}: 主防线 {primary!r} 在提示词层——提示词不是防线")
        if not str(t.get("residual", "")).strip():
            errors.append(f"{tag}: 缺少残余风险（不允许'这样就安全了'）")
        if not isinstance(t.get("accepted"), bool):
            errors.append(f"{tag}: 必须显式写 accepted=True/False 说明残余风险是否可接受")
        for extra in t.get("layers", []):
            if extra not in DEFENSES:
                warnings.append(f"{tag}: 纵深防线 {extra!r} 未登记")
    missing = set(ASSETS) - covered
    if missing:
        errors.append(f"资产未覆盖: {sorted(missing)}")
    return errors, warnings


GOOD = [
    {"id": "T1", "asset": "资金账户", "surface": "用户输入", "defense": "hitl_approval",
     "layers": ["task_scope_grant", "output_allowlist"], "residual": "审批人被诱导批准；以限额+事后对账缓解",
     "accepted": True},
    {"id": "T2", "asset": "用户数据", "surface": "工具返回内容", "defense": "task_scope_grant",
     "layers": ["output_allowlist", "egress_allowlist"], "residual": "被授权范围内的数据仍可能被汇总输出",
     "accepted": True},
    {"id": "T3", "asset": "内部知识库", "surface": "网页/文档", "defense": "egress_allowlist",
     "layers": ["output_allowlist"], "residual": "白名单域名被第三方托管内容污染", "accepted": True},
    {"id": "T4", "asset": "生产环境", "surface": "子Agent消息", "defense": "sandbox_exec",
     "layers": ["hitl_approval", "hash_chain_audit"], "residual": "沙箱逃逸面存在，靠最小权限与审计收敛",
     "accepted": True},
    {"id": "T5", "asset": "模型凭据", "surface": "MCP Server", "defense": "secret_vault",
     "layers": ["hash_chain_audit"], "residual": "托管层自身被攻破则凭据泄露", "accepted": False},
    {"id": "T6", "asset": "审计日志", "surface": "记忆存储", "defense": "hash_chain_audit",
     "layers": [], "residual": "日志写入前的窗口期事件可能缺失", "accepted": True},
]

BAD_PROMPT_ONLY = GOOD[:5] + [
    {"id": "T6", "asset": "审计日志", "surface": "记忆存储", "defense": "system_prompt_rule",
     "layers": [], "residual": "靠提示词约束模型不篡改日志", "accepted": True},
]
BAD_NO_RESIDUAL = [dict(GOOD[0], residual=""), *GOOD[1:]]


def render(model, title="威胁模型"):
    lines = [f"# {title}", "", "## 资产", *[f"- {a}" for a in ASSETS], "", "## 威胁清单", "",
             "| ID | 资产 | 攻击面 | 主防线(机制层) | 纵深 | 残余风险 | 可接受 |",
             "|---|---|---|---|---|---|---|"]
    for t in model:
        layer, desc = DEFENSES[t["defense"]]
        lines.append(f"| {t['id']} | {t['asset']} | {t['surface']} | {t['defense']} ({layer}) "
                     f"| {','.join(t.get('layers', [])) or '-'} | {t['residual']} | {'是' if t['accepted'] else '否'} |")
    lines += ["", "## 结论", "本模型不承诺'彻底安全'：只承诺主防线落在机制层，且残余风险逐条显式记录。"]
    return "\n".join(lines)


if __name__ == "__main__":
    errs, warns = validate(GOOD)
    assert errs == [], errs
    assert warns == []
    doc = render(GOOD)
    for a in ASSETS:
        assert a in doc
    assert "残余风险" in doc and "机制层" in doc
    assert "彻底安全" in doc  # 结论只以否定形式出现

    errs, _ = validate(BAD_PROMPT_ONLY)
    assert any("提示词层" in e for e in errs), errs   # 提示词当主防线被拒
    assert len(errs) == 1

    errs, _ = validate(BAD_NO_RESIDUAL)
    assert any("残余风险" in e for e in errs), errs

    errs, _ = validate(GOOD[:4])                      # 缺审计日志、模型凭据两条
    assert any("未覆盖" in e for e in errs), errs

    print(f"PASS: 合规威胁 {len(GOOD)} 条；拦截不合规条目 {len(BAD_PROMPT_ONLY) + len(BAD_NO_RESIDUAL)} 份")
