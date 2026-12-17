"""
M05 / 01 — 三层记忆的最小实现（工作 / 短期 / 长期）+ 两套分类法
验证：两套分类法是交叉的（时间层 × 认知类型）；工作记忆任务完即清、短期会话结束清、长期跨会话留
跑法：python code/M05/memory_layers.py
依赖：标准库
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum


class Layer(str, Enum):
    WORKING = "working"
    SHORT = "short"
    LONG = "long"


class Kind(str, Enum):
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PROCEDURAL = "procedural"


@dataclass
class MemoryItem:
    content: str
    layer: Layer
    kind: Kind
    source: str = ""
    ts: str = ""


@dataclass
class MemoryStore:
    items: list[MemoryItem] = field(default_factory=list)

    def add(self, item: MemoryItem):
        self.items.append(item)

    def by_layer(self, layer: Layer):
        return [i for i in self.items if i.layer is layer]

    def clear_layer(self, layer: Layer):
        before = len(self.items)
        self.items = [i for i in self.items if i.layer is not layer]
        return before - len(self.items)


if __name__ == "__main__":
    store = MemoryStore()
    store.add(MemoryItem("本轮已确认日期=12-20", Layer.WORKING, Kind.SEMANTIC))
    store.add(MemoryItem("本轮工具返回：余额 100", Layer.WORKING, Kind.EPISODIC))
    store.add(MemoryItem("会话内讨论了方案 A/B", Layer.SHORT, Kind.EPISODIC))
    store.add(MemoryItem("用户偏好中文回复", Layer.LONG, Kind.SEMANTIC, "用户确认", "2026-12-01"))
    store.add(MemoryItem("上次问的是退款流程", Layer.LONG, Kind.EPISODIC, "会话 2026-12-17"))
    store.add(MemoryItem("退款 SOP：先查订单再校验", Layer.LONG, Kind.PROCEDURAL, "流程文档 v2"))

    print("=== 组合矩阵（时间层 × 认知类型）===")
    for layer in Layer:
        kinds = sorted({i.kind.value for i in store.by_layer(layer)})
        print(f"{layer.value:7} → {kinds}")

    print("\n长期记忆条目:")
    for i in store.by_layer(Layer.LONG):
        print(f"  [{i.kind.value:10}] {i.content}  (source={i.source!r}, ts={i.ts})")

    # 任务结束：清工作记忆，短期与长期保留
    removed = store.clear_layer(Layer.WORKING)
    print(f"\n任务结束 → 清掉工作记忆 {removed} 条；剩余 {len(store.items)} 条")
    assert removed == 2 and len(store.by_layer(Layer.LONG)) == 3

    # 两套分类法是交叉的：长期记忆里三种认知类型都有
    assert {i.kind for i in store.by_layer(Layer.LONG)} == {Kind.EPISODIC, Kind.SEMANTIC, Kind.PROCEDURAL}
    print("自测通过：两套分类交叉，分层清理正确")
