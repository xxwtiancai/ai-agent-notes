"""
M01 / 08 — 五种 Workflow 模式：提示链 / 路由 / 并行 / 编排者-工作者 / 评估者-优化者
验证：路径由代码写死，模型只在节点内做判断；评估者模式必须有最大轮数出口
跑法：python code/M01/workflows.py
依赖：标准库（FakeLLM 替代真实模型，换掉 llm 即可接任意 API）
"""


class FakeLLM:
    """确定性假模型：按关键词返回，用于验证「控制流」而非模型能力。"""
    def __init__(self):
        self.calls = 0

    def __call__(self, prompt: str) -> str:
        self.calls += 1
        if "大纲" in prompt:
            return "1.现状 2.问题 3.方案"
        if "写正文" in prompt:
            return "正文：..." + prompt[:6]
        if "检查并修正" in prompt:
            return "正文：...（已修正）"
        if "分类为 refund/bug/other" in prompt:
            return "refund" if "退款" in prompt else "bug" if "报错" in prompt else "other"
        if "安全分析" in prompt:
            return "安全：无硬编码密钥"
        if "性能分析" in prompt:
            return "性能：O(n)"
        if "可读性分析" in prompt:
            return "可读性：命名清晰"
        if "汇总" in prompt:
            return "结论：包含安全/性能/可读性" if "安全" in prompt else "结论：空"
        if "拆成 3-5 个" in prompt:
            return "子任务A;子任务B"
        if "完成子任务" in prompt:
            return "done:" + prompt.split("：")[-1]
        if "根据评审修改" in prompt:
            body = prompt.split("\n")[0].split("：", 1)[1]
            return body + "（修订）"
        if "评审" in prompt:
            return "通过" if "（修订）" in prompt else "问题：需要修订"
        if "修改" in prompt:
            return prompt[: prompt.index("评审意见")].replace("根据评审修改：", "") + "（修订）"
        return "ok"


llm = FakeLLM()


# ① 提示链：固定三步，上一步输出喂下一步
def chaining(topic: str) -> str:
    outline = llm(f"给「{topic}」列大纲")
    draft = llm(f"按大纲写正文：{outline}")
    return llm(f"检查并修正：{draft}")


# ② 路由：先分类，再分派给写死的处理分支
def routing(question: str) -> str:
    kind = llm(f"把问题分类为 refund/bug/other：{question}")
    handlers = {"refund": lambda q: "转退款流程", "bug": lambda q: "转缺陷流程",
                "other": lambda q: "转人工"}
    return handlers.get(kind, handlers["other"])(question)


# ③ 并行：多个分支各自独立，再汇总（真实系统用线程/异步，这里顺序模拟）
def parallel(repo: str) -> str:
    parts = [llm(f"安全分析：{repo}"), llm(f"性能分析：{repo}"), llm(f"可读性分析：{repo}")]
    return llm("汇总：" + "\n".join(parts))


# ④ 编排者-工作者：主控拆任务（仍是写死的模板），再分派 worker
def orchestrator(goal: str) -> list[str]:
    subtasks = [t.strip() for t in llm(f"把目标拆成 3-5 个可独立完成的子任务：{goal}").split(";") if t.strip()]
    return [llm(f"完成子任务：{t}") for t in subtasks]


# ⑤ 评估者-优化者：生成 → 评审 → 修改，达标或到最大轮数必须退出
def evaluator(generate_fn, criteria: str, max_rounds: int = 3) -> tuple[str, int]:
    out = generate_fn()
    for rnd in range(1, max_rounds + 1):
        verdict = llm(f"按标准「{criteria}」评审并指出问题：{out}")
        if "通过" in verdict:
            return out, rnd
        out = llm(f"根据评审修改：{out}\n评审意见：{verdict}")
    return out, max_rounds


if __name__ == "__main__":
    assert "已修正" in chaining("Agent 工程")
    assert routing("我要退款") == "转退款流程"
    assert routing("这里报错了") == "转缺陷流程"
    summary = parallel("repo-x")
    assert summary == "结论：包含安全/性能/可读性"
    tasks = orchestrator("上线一个新功能")
    assert len(tasks) == 2 and all(t.startswith("done:") for t in tasks)
    final, rounds = evaluator(lambda: "初稿", "无错别字", max_rounds=3)
    assert "修订" in final and rounds == 2
    print("五种 workflow 全部通过（调用次数:", llm.calls, "）")
