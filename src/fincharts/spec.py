"""spec：一张图 = 一份 JSON。几何由库保证，spec 只描述数据与意图。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from typing import Any


class CheckError(AssertionError):
    """几何自检失败。"""


@dataclass
class Period:
    key: str            # 2026Q3
    label: str          # 2026 三季报


@dataclass
class Node:
    id: str
    label: str
    value: float
    col: int = 0
    color: str | None = None
    kind: str = "normal"      # normal | deduction | source


@dataclass
class Link:
    source: str
    target: str
    value: float


@dataclass
class Spec:
    type: str                         # sankey | cashflow | balance | matrix
    title: str = ""
    subtitle: str = ""
    unit: str = "亿元"
    theme: str = "default"
    periods: list[Period] = field(default_factory=list)
    nodes: list[Node] = field(default_factory=list)
    links: list[Link] = field(default_factory=list)
    data: dict[str, Any] = field(default_factory=dict)
    checks: dict[str, float] = field(default_factory=lambda: {
        "conservation": 0.5,      # 允许的绝对残差（同单位）
        "width_ratio": 0.02,      # 带宽比 vs 金额比的最大相对误差
    })
    meta: dict[str, Any] = field(default_factory=dict)

    # ---------- 校验 ----------
    def validate(self) -> None:
        if self.type not in ("sankey", "cashflow", "balance", "matrix"):
            raise ValueError(f"未知图类型：{self.type}")
        if self.type == "sankey":
            self._check_sankey()

    def _check_sankey(self) -> None:
        ids = {n.id for n in self.nodes}
        if len(ids) != len(self.nodes):
            raise ValueError("节点 id 重复")
        for l in self.links:
            if l.source not in ids or l.target not in ids:
                raise ValueError(f"链接指向不存在的节点：{l.source}->{l.target}")
            if l.value < 0:
                raise ValueError("流带金额不能为负（扣减项请用 kind=deduction 的节点表示）")
        # 守恒：每个非源节点的流入合计 == 其 value
        inflow: dict[str, float] = {}
        for l in self.links:
            inflow[l.target] = inflow.get(l.target, 0.0) + l.value
        tol = self.checks.get("conservation", 0.5)
        for n in self.nodes:
            if n.id not in inflow:
                continue
            if abs(inflow[n.id] - n.value) > tol:
                raise CheckError(
                    f"节点 {n.label} 守恒失败：流入 {inflow[n.id]:.4f} ≠ 金额 {n.value:.4f}"
                )

    # ---------- 序列化 ----------
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def dump(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=1)

    @classmethod
    def load(cls, path: str) -> "Spec":
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        return cls(
            type=raw["type"],
            title=raw.get("title", ""),
            subtitle=raw.get("subtitle", ""),
            unit=raw.get("unit", "亿元"),
            theme=raw.get("theme", "default"),
            periods=[Period(**p) for p in raw.get("periods", [])],
            nodes=[Node(**n) for n in raw.get("nodes", [])],
            links=[Link(**l) for l in raw.get("links", [])],
            data=raw.get("data", {}),
            checks=raw.get("checks", {}),
            meta=raw.get("meta", {}),
        )


def check_width_ratio(pairs: list[tuple[float, float]]) -> float:
    """尺子测试：传入若干 (渲染宽度, 金额)，宽度÷金额应为常数，返回最大相对误差。

    这是渲染后才成立的检查——spec 阶段只能校验守恒；渲染器应把实际几何
    （links 的 h 与 v）塞进 spec.meta["geometry"]，再调用本函数验收。
    """
    ratios = [w / v for w, v in pairs if v > 0]
    if not ratios:
        return 0.0
    return (max(ratios) - min(ratios)) / max(max(ratios), 1e-9)