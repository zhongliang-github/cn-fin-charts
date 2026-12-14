"""spec 校验：守恒、类型、链接完整性。"""
import pytest
from fincharts.spec import Spec, Node, Link, CheckError, check_width_ratio


def _sankey(nodes, links, tol=0.5):
    return Spec(type="sankey", nodes=nodes, links=links,
                checks={"conservation": tol, "width_ratio": 0.02})


def test_unknown_type():
    with pytest.raises(ValueError):
        Spec(type="donut").validate()


def test_link_to_missing_node():
    sp = _sankey([Node("a", "A", 10)], [Link("a", "ghost", 1)])
    with pytest.raises(ValueError):
        sp.validate()


def test_negative_flow_rejected():
    sp = _sankey([Node("a", "A", 10), Node("b", "B", -1)], [Link("a", "b", -1)])
    with pytest.raises(ValueError):
        sp.validate()


def test_conservation_ok():
    # 收入 10 = 成本 6 + 毛利 4
    sp = _sankey(
        [Node("rev", "收入", 10), Node("cogs", "成本", 6), Node("gp", "毛利", 4)],
        [Link("rev", "cogs", 6), Link("rev", "gp", 4)],
    )
    sp.validate()


def test_conservation_breaks():
    # 毛利节点只写了 3，但流入 4 → 必须报错
    sp = _sankey(
        [Node("rev", "收入", 10), Node("cogs", "成本", 6), Node("gp", "毛利", 3)],
        [Link("rev", "cogs", 6), Link("rev", "gp", 4)],
    )
    with pytest.raises(CheckError):
        sp.validate()


def test_ruler_test_passes_for_proportional_widths():
    # 渲染宽度 320 与 213，金额 4.56 与 3.04 → 比例应一致
    assert check_width_ratio([(320.0, 4.56), (213.4, 3.04)]) < 0.001


def test_ruler_test_catches_wrong_widths():
    # 金额差 2.45 倍，宽度却一样 → 必须报错
    assert check_width_ratio([(320.0, 4.56), (320.0, 1.86)]) > 0.4


def test_roundtrip(tmp_path):
    sp = _sankey([Node("rev", "收入", 10), Node("cogs", "成本", 10)],
                 [Link("rev", "cogs", 10)])
    p = tmp_path / "s.json"
    sp.dump(str(p))
    again = Spec.load(str(p))
    assert again.type == "sankey" and len(again.links) == 1