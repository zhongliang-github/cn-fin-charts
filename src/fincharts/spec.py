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
        elif self.type == "cashflow":
            self._check_cashflow()
        elif self.type == "balance":
            self._check_balance()

    # ---------- cashflow：分项合计 / 净额 ----------
    def _check_cashflow(self) -> None:
        d = self.data or {}
        quarters = d.get("quarters") or []
        data = d.get("data") or {}
        if not quarters or not data:
            raise ValueError("cashflow spec.data 需要 quarters 与 data 两个字段")
        # 单位＝万元；数据管线把 >1 万元的残差并入「其他」，剩余误差 ≤1 万元
        tol = 1.0
        for q in quarters:
            rec = data.get(q) or {}
            for act in ("op", "iv", "fi"):
                r = rec.get(act) or {}
                inT, outT, net = r.get("inT"), r.get("outT"), r.get("net")
                if inT is None or outT is None or net is None:
                    continue
                ins = sum(x.get("v", 0) for x in (r.get("ins") or []))
                outs = sum(x.get("v", 0) for x in (r.get("outs") or []))
                if abs(ins - inT) > tol:
                    raise CheckError(f"{q}/{act} 流入分项合计 {ins:.4f} ≠ 小计 {inT:.4f}")
                if abs(outs - outT) > tol:
                    raise CheckError(f"{q}/{act} 流出分项合计 {outs:.4f} ≠ 小计 {outT:.4f}")
                if abs((inT - outT) - net) > tol:
                    raise CheckError(f"{q}/{act} 净额 {net:.4f} ≠ 流入 {inT:.4f} − 流出 {outT:.4f}")

    # ---------- balance：每侧合计 == 总资产 ----------
    def _check_balance(self) -> None:
        d = self.data or {}
        recs = d.get("recs") or []
        if not recs:
            raise ValueError("balance spec.data 需要 recs（请用 make-spec balance 生成）")
        items = [it.get("n") for it in (d.get("items") or [])]
        assets = set(d.get("assets") or [])
        if not items or not assets:
            raise ValueError("balance spec.data 需要 items 与 assets")
        for r in recs:
            ta = r.get("ta")
            if not ta:
                continue
            v = r.get("v") or {}
            # 相对容差 0.01%（金额单位＝亿元；残差兜底后本应严格相等）
            lim = max(abs(ta) * 1e-4, 1e-4)
            a_sum = sum((v.get(k) or 0) for k in assets)
            o_sum = sum((v.get(k) or 0) for k in items if k not in assets)
            if abs(a_sum - ta) > lim:
                raise CheckError(f"{r.get('q')} 资产侧合计 {a_sum:.4f} ≠ 总资产 {ta:.4f}")
            if abs(o_sum - ta) > lim:
                raise CheckError(f"{r.get('q')} 负债权益侧合计 {o_sum:.6f} ≠ 总资产 {ta:.6f}")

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