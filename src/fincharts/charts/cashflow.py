"""现金流三合一：左抵消条 / 右近 8 期净额柱 / 下 流入-流出 明细（带色块）。"""
from __future__ import annotations

import json
from importlib import resources


def render(spec) -> str:
    """spec.data 需含：quarters[], data{quarter:{op|iv|fi:{ins[],outs[],inT,outT,net}}}"""
    d = spec.data
    if "quarters" not in d or "data" not in d:
        raise ValueError("cashflow spec.data 需要 quarters 与 data 两个字段")

    tpl = resources.files("fincharts").joinpath("templates/cashflow.html").read_text(encoding="utf-8")
    payload = json.dumps({"quarters": d["quarters"], "data": d["data"]}, ensure_ascii=False)
    title = spec.title or "现金流量表"
    return (tpl
            .replace("__DATA__", payload)
            .replace("__TITLE__", title))
