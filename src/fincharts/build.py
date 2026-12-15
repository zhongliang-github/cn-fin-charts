"""iFinD F9 CSV → bundle.json（三表 + 规范名 + 单季 + 现金流三合一视图）。"""
from __future__ import annotations

import csv
import os
import re

SKIP = {"上市前/上市后", "报表格式", "报表类型", "原始货币", "数据类型",
        "审计意见(境内)", "审计意见(境外)", "会计师事务所", "报表会计准则",
        "公告日期", "数据来源"}

ALIAS = {
    "income": {"营业收入": ["营业总收入", "其中：营业收入"],
               "营业成本": ["其中：营业成本", "营业成本"],
               "营业利润": ["三、营业利润"], "利润总额": ["四、利润总额"],
               "净利润": ["五、净利润"], "归母净利": ["归属于母公司所有者的净利润"],
               "销售费用": ["销售费用"], "管理费用": ["管理费用"],
               "研发费用": ["研发费用"], "财务费用": ["财务费用"],
               "税金及附加": ["税金及附加"], "其他收益": ["加：其他收益", "其他收益"]},
    "balance": {"资产总计": ["资产总计"], "负债合计": ["负债合计"],
                "归母权益": ["归属于母公司所有者权益合计"], "货币资金": ["货币资金"],
                "应收票据及应收账款": ["应收票据及应收账款"], "存货": ["存货"],
                "固定资产": ["固定资产合计", "其中：固定资产"],
                "在建工程": ["在建工程合计", "其中：在建工程"]},
    "cashflow": {"经营净额": ["经营活动产生的现金流量净额"],
                 "投资净额": ["投资活动产生的现金流量净额"],
                 "筹资净额": ["筹资活动产生的现金流量净额"],
                 "经营流入": ["经营活动现金流入小计"], "经营流出": ["经营活动现金流出小计"],
                 "购建长期资产": ["购建固定资产、无形资产和其他长期资产支付的现金"],
                 "购买商品付现": ["购买商品、接受劳务支付的现金"],
                 "销售商品收现": ["销售商品、提供劳务收到的现金"],
                 "支付职工": ["支付给职工以及为职工支付的现金"],
                 "支付税费": ["支付的各项税费"],
                 "取得借款": ["取得借款收到的现金"], "偿还债务": ["偿还债务支付的现金"]},
}

ACT_ITEMS = {
    "op": {"name": "经营活动",
           "ins": [("销售商品、提供劳务收到的现金", "销售商品收现"),
                   ("收到其他与经营活动有关的现金", "其他经营流入")],
           "outs": [("购买商品、接受劳务支付的现金", "购买商品付现"),
                    ("支付给职工以及为职工支付的现金", "支付职工"),
                    ("支付的各项税费", "支付税费"),
                    ("支付其他与经营活动有关的现金", "其他经营流出")],
           "inT": "经营活动现金流入小计", "outT": "经营活动现金流出小计",
           "net": "经营活动产生的现金流量净额"},
    "iv": {"name": "投资活动",
           "ins": [("收回投资收到的现金", None), ("取得投资收益收到的现金", None),
                   ("处置固定资产、无形资产和其他长期资产收回的现金净额", None)],
           "outs": [("购建固定资产、无形资产和其他长期资产支付的现金", "购建长期资产"),
                    ("投资支付的现金", "投资支付现金")],
           "inT": "投资活动现金流入小计", "outT": "投资活动现金流出小计",
           "net": "投资活动产生的现金流量净额"},
    "fi": {"name": "筹资活动",
           "ins": [("取得借款收到的现金", "取得借款"), ("收到其他与筹资活动有关的现金", None)],
           "outs": [("偿还债务支付的现金", "偿还债务"),
                    ("分配股利、利润或偿付利息支付的现金", "分配股利利息"),
                    ("支付其他与筹资活动有关的现金", None)],
           "inT": "筹资活动现金流入小计", "outT": "筹资活动现金流出小计",
           "net": "筹资活动产生的现金流量净额"},
}


def norm_period(t: str) -> str:
    y = re.sub(r"\D", "", t)[:4]
    if "一季" in t: return y + "Q1"
    if "中报" in t or "半年" in t: return y + "Q2"
    if "三季" in t: return y + "Q3"
    return y + "Q4"


def label(q: str) -> str:
    return q[:4] + {"1": " 一季报", "2": " 中报", "3": " 三季报", "4": " 年报"}.get(q[-1], "")


def _find(d: str, kw: str):
    for f in sorted(os.listdir(d)):
        if kw in f and f.endswith(".csv") and "单季度" not in f:
            return os.path.join(d, f)
    return None


def _load(path: str):
    rows = list(csv.reader(open(path, encoding="utf-8-sig")))
    per = [norm_period(c) for c in rows[2][1:] if c.strip()]
    data = {}
    for r in rows[3:]:
        if not r or not r[0].strip():
            continue
        name = r[0].strip()
        if name in SKIP:
            continue
        vals = []
        for x in r[1:1 + len(per)]:
            s = (x or "").replace(",", "").strip()
            try:
                vals.append(None if s in ("", "--", "---") else float(s))
            except ValueError:
                vals.append(None)
        vals += [None] * (len(per) - len(vals))
        if all(v is None for v in vals):
            continue
        data.setdefault(name, vals)
    # 期次顺序归一：_single 假设 i+1 是上一期，因此内部统一「新→旧」
    if per and per[0] < per[-1]:
        per = per[::-1]
        data = {k: v[::-1] for k, v in data.items()}
    return per, data


def _single(arr, i, per):
    if arr is None or i >= len(arr) or arr[i] is None:
        return None
    if per[i].endswith("Q1"):
        return arr[i]
    nxt = i + 1
    if nxt < len(per) and per[nxt][:4] == per[i][:4] and int(per[i][-1]) == int(per[nxt][-1]) + 1:
        if arr[nxt] is None:
            return None
        return arr[i] - arr[nxt]
    return None


def _pick(data, names):
    for n in names:
        if n in data:
            return data[n]
    return None


def build_from_ifind(d: str) -> dict:
    tabs = {}
    for key, kw in (("income", "利润表"), ("balance", "资产负债表"), ("cashflow", "现金流量表")):
        p = _find(d, kw)
        if p:
            tabs[key] = _load(p)
    if not tabs:
        raise FileNotFoundError(f"{d} 下没找到三表 CSV")
    master = max((t[0] for t in tabs.values()), key=len)
    out = {"periods": master, "labels": [label(q) for q in master]}

    for key, (per, data) in tabs.items():
        idx = {q: i for i, q in enumerate(per)}
        out[key] = {n: [(arr[idx[q]] if q in idx else None) for q in master]
                    for n, arr in data.items()}

    out["canon"] = {}
    for key, mp in ALIAS.items():
        if key not in out:
            continue
        out["canon"][key] = {c: _pick(out[key], names) for c, names in mp.items()
                             if _pick(out[key], names) is not None}

    out["single"] = {k: {n: [_single(v, i, master) for i in range(len(master))] for n, v in out[k].items()}
                     for k in ("income", "cashflow") if k in out}
    out["single_canon"] = {k: {n: [_single(v, i, master) for i in range(len(master))] for n, v in d_.items()}
                           for k, d_ in out["canon"].items() if k in ("income", "cashflow")}

    out["cashflow_view"] = _cashflow_view(out.get("single", {}).get("cashflow", {}), master)
    return out


def _cashflow_view(single: dict, periods: list) -> dict:
    """把单季现金流整理成三合一页面需要的结构。"""
    if not single:
        return {}
    quarters, data = [], {}
    for i, q in enumerate(periods):
        rec = {}
        for k, cfg in ACT_ITEMS.items():
            ins = [(lab or key, single.get(key, [None] * len(periods))[i])
                   for key, lab in cfg["ins"]]
            outs = [(lab or key, single.get(key, [None] * len(periods))[i])
                    for key, lab in cfg["outs"]]
            inT = single.get(cfg["inT"], [None] * len(periods))[i]
            outT = single.get(cfg["outT"], [None] * len(periods))[i]
            net = single.get(cfg["net"], [None] * len(periods))[i]
            ins = [{"n": n, "v": v} for n, v in ins if v is not None]
            outs = [{"n": n, "v": v} for n, v in outs if v is not None]
            if inT is not None:
                rest = inT - sum(x["v"] for x in ins)
                if abs(rest) > 1:      # 残差可正可负（个别明细在单季差分后为负）
                    ins.append({"n": "其他流入", "v": rest})
            if outT is not None:
                rest = outT - sum(x["v"] for x in outs)
                if abs(rest) > 1:
                    outs.append({"n": "其他流出", "v": rest})
            rec[k] = {"ins": ins, "outs": outs, "inT": inT, "outT": outT, "net": net}
        if rec["op"]["net"] is None:
            continue
        quarters.append(q)
        data[q] = rec
    return {"quarters": quarters, "data": data}