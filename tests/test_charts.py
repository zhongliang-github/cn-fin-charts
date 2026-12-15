"""balance 模块：make_view / render / validate。"""
import pytest

from fincharts import spec as spec_mod
from fincharts.charts import MAKERS, render
from fincharts.charts.balance import make_view


def _bundle():
    periods = ["2025Q2", "2025Q1"]  # 新→旧
    bal = {
        "资产总计": [1000.0, 900.0],
        "流动资产合计": [400.0, 380.0],
        "货币资金": [100.0, 90.0], "应收账款": [80.0, 70.0], "应收款项融资": [0.0, 0.0],
        "存货": [150.0, 140.0], "合同资产": [30.0, 30.0], "预付款项": [10.0, 10.0],
        "非流动资产合计": [600.0, 520.0],
        "固定资产合计": [300.0, 280.0], "在建工程合计": [50.0, 40.0],
        "长期股权投资": [20.0, 20.0], "无形资产": [30.0, 30.0], "商誉": [0.0, 0.0],
        "流动负债合计": [300.0, 280.0],
        "短期借款": [100.0, 100.0], "应付票据及应付账款": [150.0, 140.0],
        "合同负债": [30.0, 20.0], "应交税费": [10.0, 10.0],
        "一年内到期的非流动负债": [10.0, 10.0],
        "非流动负债合计": [300.0, 260.0], "长期借款": [200.0, 200.0],
        "归属于母公司所有者权益合计": [380.0, 350.0],
        "实收资本(或股本)": [50.0, 50.0], "资本公积": [200.0, 200.0], "盈余公积": [20.0, 20.0],
        "少数股东权益": [20.0, 10.0],
    }
    return {"periods": periods, "labels": ["2025 中报", "2025 一季报"], "balance": bal}


def test_balance_view_sums_match_total():
    d = make_view(_bundle())
    assert [r["q"] for r in d["recs"]] == ["2025Q1", "2025Q2"], "视图按期次升序"
    for r in d["recs"]:
        ta = r["ta"]
        assert abs(sum(r["v"][k] or 0 for k in d["assets"]) - ta) < 1e-6   # 资产侧 = 总资产
        non_assets = sum(v or 0 for k, v in r["v"].items() if k not in set(d["assets"]))
        assert abs(non_assets - ta) < 1e-6                                  # 负债权益侧 = 总资产
    last = d["recs"][-1]
    assert abs(last["ta"] - 0.1) < 1e-9           # 1000 万元 → 0.1 亿元
    assert abs(last["lev"] - 60.0) < 1e-6          # 600/1000 = 60%


def test_balance_render_and_check():
    d = make_view(_bundle())
    sp = spec_mod.Spec(type="balance", title="测试公司 · 资产负债结构", data=d)
    sp.validate()
    html = render(sp)
    assert "测试公司 · 资产负债结构" in html
    assert "__DATA__" not in html and "__FOOTER__" not in html
    assert '"recs"' in html and len(html) > 5000
    assert "xianhui_" not in html, "不应残留写死的旧页面导航链接"
    assert "function fit()" in html, "应带响应式宽度计算（平板竖屏按容器宽重算几何）"


def test_balance_validate_rejects_unbalanced():
    d = make_view(_bundle())
    d["recs"][-1]["ta"] = d["recs"][-1]["ta"] * 2     # 总资产改大，两侧不再等于总资产
    with pytest.raises(spec_mod.CheckError):
        spec_mod.Spec(type="balance", data=d).validate()


def test_makers_registry_has_balance():
    assert "balance" in MAKERS


def test_cashflow_validate_rejects_bad_items():
    d = {"quarters": ["2025Q2"], "data": {"2025Q2": {"op": {
        "inT": 100, "outT": 60, "net": 40,
        "ins": [{"n": "a", "v": 90}], "outs": [{"n": "b", "v": 60}]}}}}
    with pytest.raises(spec_mod.CheckError):
        spec_mod.Spec(type="cashflow", data=d).validate()
