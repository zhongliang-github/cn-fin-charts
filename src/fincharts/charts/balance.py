"""资产负债色块图：块高＝占总资产比、块长＝变化率、0 刻度在 1/4 与 3/4。

spec.data 结构（与历史页面一致）：
  recs  : 按期次升序的列表，每项 {d, q, ta, v:{科目:亿元|None}, lev, yoy:{}, qoq:{}}
  items : [{n, g, c}]；assets/liab/eq 三组科目名；groups {科目: 组}
金额单位：亿元。
"""
from __future__ import annotations

import json
from importlib import resources

BS_ITEMS = [
    ("货币资金", "AC", ("k", ["货币资金"])),
    ("应收账款", "AC", ("k", ["应收账款"])),
    ("应收款项融资", "AC", ("k", ["应收款项融资"])),
    ("存货", "AC", ("k", ["存货"])),
    ("合同资产", "AC", ("k", ["合同资产"])),
    ("预付款项", "AC", ("k", ["预付款项"])),
    ("其他流动资产", "AC", ("res", ["流动资产合计"],
                        ["货币资金", "应收账款", "应收款项融资", "存货", "合同资产", "预付款项"])),
    ("固定资产", "AN", ("k", ["固定资产合计", "其中：固定资产", "固定资产"])),
    ("在建工程", "AN", ("k", ["在建工程合计", "其中：在建工程", "在建工程"])),
    ("长期股权投资", "AN", ("k", ["长期股权投资"])),
    ("无形资产", "AN", ("k", ["无形资产"])),
    ("商誉", "AN", ("k", ["商誉"])),
    ("递延所得税及其他非流动", "AN", ("res", ["非流动资产合计"],
                              ["固定资产", "在建工程", "长期股权投资", "无形资产", "商誉"])),
    ("短期借款", "LC", ("k", ["短期借款"])),
    ("应付票据及应付账款", "LC", ("k", ["应付票据及应付账款"])),
    ("合同负债", "LC", ("k", ["合同负债"])),
    ("应交税费", "LC", ("k", ["应交税费"])),
    ("一年内到期非流动负债", "LC", ("k", ["一年内到期的非流动负债", "一年内到期非流动负债"])),
    ("其他流动负债", "LC", ("res", ["流动负债合计"],
                       ["短期借款", "应付票据及应付账款", "合同负债", "应交税费", "一年内到期非流动负债"])),
    ("长期借款", "LN", ("k", ["长期借款"])),
    ("其他非流动负债", "LN", ("res", ["非流动负债合计"], ["长期借款"])),
    ("实收资本", "E", ("k", ["实收资本(或股本)", "实收资本", "股本"])),
    ("资本公积", "E", ("k", ["资本公积"])),
    ("盈余公积", "E", ("k", ["盈余公积"])),
    ("未分配利润及其他", "E", ("res", ["归属于母公司所有者权益合计"],
                          ["实收资本", "资本公积", "盈余公积"])),
    ("少数股东权益", "E", ("k", ["少数股东权益"])),
]

BS_COLORS = {
    "AC": ["#123f6b", "#1b5390", "#2568ad", "#357fc4", "#4e96d6", "#79b1e4", "#a8cbf0"],
    "AN": ["#0e4450", "#16606e", "#1f7e8f", "#2f9cae", "#63bdcb"],
    "LC": ["#6f1a10", "#8e2318", "#a63324", "#bd4a34", "#d16a51", "#e2907a"],
    "LN": ["#4a0f08", "#5f150c"],
    "E": ["#6d500b", "#8a670f", "#a97f16", "#c4972c", "#dcb14b"],
}


def _row(tbl, names):
    for n in names:
        if n in tbl:
            return tbl[n]
    return None


def make_view(bundle):
    """bundle（iFinD CSV 口径，万元）→ 色块图数据（亿元，按升序排列）。"""
    bal = bundle.get("balance") or {}
    periods = bundle.get("periods") or []
    n = len(periods)
    if not n:
        raise ValueError("bundle 里没有 periods，无法生成资产负债表视图")

    # 逐期取数（万元）
    rows = []
    for i in range(n):
        ta_raw = _row(bal, ["资产总计"])
        if ta_raw is None or i >= len(ta_raw) or ta_raw[i] is None:
            continue
        vals = {}
        for name, _g, spec in BS_ITEMS:
            if spec[0] == "k":
                r = _row(bal, spec[1])
                v = r[i] if r is not None and i < len(r) else None
            else:
                total = _row(bal, spec[1])
                tv = total[i] if total is not None and i < len(total) else None
                if tv is None:
                    v = None
                else:
                    v = tv
                    for src in spec[2]:
                        sr = _row(bal, BS_ALIAS[src]) if src in BS_ALIAS else _row(bal, [src])
                        if sr is not None and i < len(sr) and sr[i] is not None:
                            v -= sr[i]
            vals[name] = None if v is None else v / 1e4
        rows.append({"i": i, "ta": ta_raw[i] / 1e4, "v": vals})

    rows.reverse()  # 升序（旧 → 新），模板默认显示最后一期

    # 末项兜底：消除舍入残差，保证每侧严格等于总资产
    a_names = [n_ for n_, g, _ in BS_ITEMS if g.startswith("A")]
    b_names = [n_ for n_, g, _ in BS_ITEMS if not g.startswith("A")]
    for r in rows:
        ta = r["ta"]
        if not ta:
            continue
        a_sum = sum((r["v"][k] or 0) for k in a_names)
        r["v"][a_names[-1]] = (r["v"][a_names[-1]] or 0) + (ta - a_sum)
        b_sum = sum((r["v"][k] or 0) for k in b_names)
        r["v"][b_names[-1]] = (r["v"][b_names[-1]] or 0) + (ta - b_sum)

    # 同比/环比
    out_recs = []
    for j, r in enumerate(rows):
        org_i = r["i"]
        yoy, qoq = {}, {}
        for name, _g, _s in BS_ITEMS:
            cur = r["v"][name]
            b4 = rows[j - 4]["v"][name] if j >= 4 else None
            b1 = rows[j - 1]["v"][name] if j >= 1 else None
            yoy[name] = (cur / b4 - 1) if (cur is not None and b4 not in (None, 0)) else None
            qoq[name] = (cur / b1 - 1) if (cur is not None and b1 not in (None, 0)) else None
        out_recs.append({
            "d": _date_of(periods[org_i]),
            "q": periods[org_i],
            "ta": r["ta"],
            "v": r["v"],
            "lev": _lev(bundle, org_i),
            "yoy": yoy,
            "qoq": qoq,
        })

    color = {}
    cnt = {"AC": 0, "AN": 0, "LC": 0, "LN": 0, "E": 0}
    for n_, g, _ in BS_ITEMS:
        color[n_] = BS_COLORS[g][cnt[g] % len(BS_COLORS[g])]
        cnt[g] += 1
    return {
        "recs": out_recs,
        "items": [{"n": n_, "g": g, "c": color[n_]} for n_, g, _ in BS_ITEMS],
        "assets": a_names,
        "liab": [n_ for n_, g, _ in BS_ITEMS if g.startswith("L")],
        "eq": [n_ for n_, g, _ in BS_ITEMS if g == "E"],
        "groups": {n_: g for n_, g, _ in BS_ITEMS},
    }


# 「res」残差计算里用到的显示名 → 实际取数行名（与 BS_ITEMS 的 k 定义保持一致）
BS_ALIAS = {
    "货币资金": ["货币资金"], "应收账款": ["应收账款"], "应收款项融资": ["应收款项融资"],
    "存货": ["存货"], "合同资产": ["合同资产"], "预付款项": ["预付款项"],
    "固定资产": ["固定资产合计", "其中：固定资产", "固定资产"],
    "在建工程": ["在建工程合计", "其中：在建工程", "在建工程"],
    "长期股权投资": ["长期股权投资"], "无形资产": ["无形资产"], "商誉": ["商誉"],
    "短期借款": ["短期借款"], "应付票据及应付账款": ["应付票据及应付账款"],
    "合同负债": ["合同负债"], "应交税费": ["应交税费"],
    "一年内到期非流动负债": ["一年内到期的非流动负债", "一年内到期非流动负债"],
    "长期借款": ["长期借款"],
    "实收资本": ["实收资本(或股本)", "实收资本", "股本"], "资本公积": ["资本公积"], "盈余公积": ["盈余公积"],
}


def _date_of(q: str) -> str:
    """2026Q3 → 2026-09-30（估计，仅用于显示）。"""
    try:
        y, k = q[:4], int(q[-1])
    except Exception:
        return ""
    return f"{y}-{ {1:'03-31',2:'06-30',3:'09-30',4:'12-31'}.get(k,'') }"


def _lev(bundle, i):
    bal = bundle.get("balance") or {}
    tr = _row(bal, ["资产总计"])
    if tr is None or i >= len(tr) or tr[i] in (None, 0):
        return None
    lr = _row(bal, ["负债合计"])
    if lr is not None and i < len(lr) and lr[i] is not None:
        liab = lr[i]
    else:
        lr = _row(bal, ["流动负债合计"]) or []
        nr = _row(bal, ["非流动负债合计"]) or []
        if not lr or not nr:
            return None
        liab = (lr[i] if i < len(lr) and lr[i] is not None else 0) + (nr[i] if i < len(nr) and nr[i] is not None else 0)
    return round(liab / tr[i] * 100, 1)


def _footer(spec, data) -> str:
    recs = data.get("recs") or []
    first = recs[0]["q"] if recs else ""
    last = recs[-1]["q"] if recs else ""
    n = len(recs)
    name = spec.meta.get("name") or spec.title or ""
    return (
        f"<b>数据：</b>{name} 定期报告（合并资产负债表）｜"
        f"<b>区间：</b>{first}–{last}，共 {n} 期，不含未来期次｜"
        f"<b>口径：</b>占比＝该项 ÷ 总资产；同比＝本期 ÷ 上年同期 − 1；环比＝本期 ÷ 上一季度 − 1｜"
        f"<b>横轴：</b>0 轴位于资产侧 1/4、负债权益侧 3/4，两侧各自按本侧最大变化率自适应；"
        f"增长向外、收缩向中间，0 变化保留最小可见厚度"
    )


def render(spec) -> str:
    data = spec.data
    if not data or "recs" not in data:
        raise ValueError("balance spec.data 需要 recs（请用 make-spec balance 生成）")
    tpl = resources.files("fincharts").joinpath("templates/balance.html").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    title = spec.title or "资产负债结构"
    return (tpl
            .replace("__TITLE__", title)
            .replace("__FOOTER__", _footer(spec, data))
            .replace("__DATA__", payload))
