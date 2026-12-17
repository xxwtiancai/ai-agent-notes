"""
M02 / 01 — 手写 ReAct Agent（不依赖任何 agent 框架）
验证：不 import 框架也能跑通「推理 → 工具 → 观察 → 再推理」的闭环，并带失败重试
跑法：python code/M02/react_agent.py
依赖：标准库即可（接真实模型时替换 FakeLLM 为 openai/anthropic SDK）
"""
from __future__ import annotations
import re
import time
from typing import Callable

# ---------------------------------------------------------------- 工具

def _weather(city: str) -> str:
    # 真实项目请接天气 API；这里是确定性桩，便于自测
    table = {"北京": "晴 6°C", "上海": "多云 11°C", "深圳": "小雨 19°C"}
    if city not in table:
        raise ValueError(f"未知城市 {city}，可选：{list(table)}")
    return table[city]


def _calc(expr: str) -> str:
    # 只允许数字、空格与运算符，避免 eval 注入
    if not re.fullmatch(r"[0-9+\-*/(). ]+", expr):
        raise ValueError(f"表达式不合法：{expr}")
    return str(eval(expr, {"__builtins__": {}}, {}))


TOOLS: dict[str, Callable[..., str]] = {"weather": _weather, "calc": _calc}


def call_tool(name: str, arg: str) -> str:
    """执行工具，带失败重试（只对可重试错误；参数错不重试）。"""
    if name not in TOOLS:
        return f"错误：没有工具 {name}，可用：{list(TOOLS)}"
    last = ""
    for attempt in range(2):                      # 最多重试 2 次
        try:
            return TOOLS[name](arg)
        except Exception as e:                    # 参数错：不重试，把可行动信息给模型
            last = str(e)
            if isinstance(e, TypeError):
                break
        time.sleep(0.01)
    return f"错误：{last}"


# ---------------------------------------------------------------- 模型（可替换）

class FakeLLM:
    """确定性桩：模拟「模型根据观察决定下一步」。接真实模型时实现同一个 chat()。"""

    def chat(self, prompt: str) -> str:
        if "Observation: 未知城市" in prompt or "错误：" in prompt:
            return "Thought: 上一步失败了，换成已支持的城市\nAction: weather(北京)"
        if "Observation: 92" in prompt:
            return "Final Answer: 北京晴 6°C，计算结果 92"
        if "Observation: 晴" in prompt or "Observation: 多云" in prompt:
            return "Thought: 拿到天气了，接下来要算温差需要的数字\nAction: calc(120-28)"
        if "Observation" not in prompt:
            return "Thought: 先查北京的天气\nAction: weather(北京)"
        return "Final Answer: 完成"

    def __call__(self, prompt: str) -> str:
        return self.chat(prompt)


# ---------------------------------------------------------------- 主循环

SYSTEM = """你是一个 ReAct Agent。只能按下面的格式输出：
Thought: 你的思考
Action: 工具名(参数)
（可多轮）
Final Answer: 最终答案
可用工具：weather(城市) / calc(数学表达式)
"""


def react(question: str, llm, max_steps: int = 6) -> str:
    trace: list[str] = []
    for _ in range(max_steps):
        prompt = SYSTEM + f"\n问题：{question}\n" + "\n".join(trace)
        out = llm(prompt)
        m_final = re.search(r"Final Answer:\s*(.+)", out)
        if m_final:
            return m_final.group(1).strip()
        m_act = re.search(r"Action:\s*(\w+)\((.+?)\)", out)
        if m_act:
            name, arg = m_act.group(1), m_act.group(2).strip()
            obs = call_tool(name, arg)
            trace.append(f"Thought: （略）\nAction: {name}({arg})\nObservation: {obs}")
        else:
            trace.append("Observation: 格式错误，请用 Thought / Action / Final Answer")
    return "超过最大步数，未完成"


if __name__ == "__main__":
    print("问：北京天气怎么样？顺便算一下 120-28")
    ans = react("北京天气怎么样？顺便算一下 120-28", FakeLLM())
    print("答：", ans)
    assert "晴" in ans and "92" in ans
    print("自测通过：未 import 任何 agent 框架")
