"""数据管道：iFinD CSV → bundle（期次归一 / 单季差分 / 残差并入其他）。"""
import csv
import os

from fincharts.build import build_from_ifind


def _write_csv(path, title, periods, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([f"{title}（证券代码：000001.SZ 名称：测试公司）"])
        w.writerow(["（单位：万元，CNY）"])
        w.writerow([""] + periods)
        for r in rows:
            w.writerow(r)


def test_build_normalizes_period_order_and_single(tmp_path):
    # 故意用「旧→新」的期次顺序导出，验证归一为「新→旧」后单季差分仍正确
    periods = ["2025 一季报", "2025 中报"]
    rows = [
        ["经营活动现金流入小计", 200, 500],
        ["销售商品、提供劳务收到的现金", 150, 400],
        ["收到其他与经营活动有关的现金", 20, 60],
        ["经营活动现金流出小计", 100, 300],
        ["经营活动产生的现金流量净额", 100, 200],
    ]
    _write_csv(os.path.join(tmp_path, "测试-现金流量表.csv"), "现金流量表", periods, rows)
    b = build_from_ifind(str(tmp_path))
    assert b["periods"] == ["2025Q2", "2025Q1"], "期次应归一为新→旧"

    q2 = b["cashflow_view"]["data"]["2025Q2"]["op"]
    assert q2["inT"] == 300 and q2["outT"] == 200 and q2["net"] == 100
    assert abs(sum(x["v"] for x in q2["ins"]) - q2["inT"]) < 1e-9, "分项（含其他）应等于小计"
    assert any(x["n"] == "其他流入" and abs(x["v"] - 10) < 1e-9 for x in q2["ins"])

    q1 = b["cashflow_view"]["data"]["2025Q1"]["op"]
    assert q1["inT"] == 200 and q1["net"] == 100, "Q1 直接取累计值"


def test_view_passes_cashflow_validation(tmp_path):
    from fincharts.spec import Spec
    periods = ["2025 一季报", "2025 中报"]
    rows = [
        ["经营活动现金流入小计", 200, 500],
        ["销售商品、提供劳务收到的现金", 150, 400],
        ["收到其他与经营活动有关的现金", 20, 60],
        ["经营活动现金流出小计", 100, 300],
        ["经营活动产生的现金流量净额", 100, 200],
    ]
    _write_csv(os.path.join(tmp_path, "测试-现金流量表.csv"), "现金流量表", periods, rows)
    b = build_from_ifind(str(tmp_path))
    Spec(type="cashflow", data=b["cashflow_view"]).validate()


def test_negative_residual_is_kept(tmp_path):
    """残差为负（分项合计大于小计）也要并入「其他」，不能丢，否则不守恒。"""
    periods = ["2025 一季报", "2025 中报"]
    rows = [
        ["经营活动现金流入小计", 200, 400],
        ["销售商品、提供劳务收到的现金", 200, 300],   # 单季：Q2 = 100
        ["收到其他与经营活动有关的现金", 50, 120],     # 单季：Q2 = 70
        ["经营活动现金流出小计", 100, 200],
        ["经营活动产生的现金流量净额", 100, 200],
    ]
    _write_csv(os.path.join(tmp_path, "测试-现金流量表.csv"), "现金流量表", periods, rows)
    b = build_from_ifind(str(tmp_path))
    q2 = b["cashflow_view"]["data"]["2025Q2"]["op"]
    assert q2["inT"] == 200
    assert abs(sum(x["v"] for x in q2["ins"]) - q2["inT"]) < 1e-9
