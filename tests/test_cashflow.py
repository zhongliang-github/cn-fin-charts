"""现金流三合一：用合成数据跑通 build → spec → render。"""
import json
import os

from fincharts import spec as spec_mod
from fincharts.charts import render


def _bundle():
    here = os.path.dirname(__file__)
    with open(os.path.join(here, "..", "examples", "demo-bundle.json"), encoding="utf-8") as f:
        return json.load(f)


def test_cashflow_view_shape():
    b = _bundle()
    view = b["cashflow_view"]
    assert view["quarters"], "示例数据应有季度"
    q = view["quarters"][-1]
    rec = view["data"][q]["op"]
    assert rec["inT"] is not None and rec["outT"] is not None
    assert abs(sum(x["v"] for x in rec["ins"]) - rec["inT"]) < 1e-6, "流入分项应等于合计"
    assert abs(sum(x["v"] for x in rec["outs"]) - rec["outT"]) < 1e-6, "流出分项应等于合计"


def test_render_contains_all_pieces():
    b = _bundle()
    sp = spec_mod.Spec(type="cashflow", title="示例公司 · 现金流量表", data=b["cashflow_view"])
    html = render(sp)
    for token in ("经营活动", "投资活动", "筹资活动", "净额", "__DATA__"):
        if token == "__DATA__":
            assert token not in html, "占位符必须被替换"
        else:
            assert token in html
    assert "NaN" not in html.replace("NaN,", "")
