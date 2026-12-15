"""命令行入口。"""
from __future__ import annotations

import argparse
import json
import sys

from . import spec as spec_mod
from .charts import MAKERS, RENDERERS, render


DEFAULT_TITLE = {
    "cashflow": "现金流量表",
    "balance": "资产负债结构",
    "sankey": "利润桥",
    "matrix": "报表矩阵",
}

DEFAULT_SUBTITLE = {
    "cashflow": "三类活动各自一张表：流入流出同起点，重叠即抵消",
    "balance": "块高＝占总资产比、块长＝变化率，0 刻度在 1/4 与 3/4",
    "sankey": "宽度＝金额，每一分钱都能顺着流带找到去处",
    "matrix": "单期全科目：金额/同比/环比/占比",
}


def cmd_build_data(a):
    from .build import build_from_ifind
    bundle = build_from_ifind(a.dir)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(bundle, f, ensure_ascii=False)
    print(f"→ {a.out}")


def cmd_make_spec(a):
    with open(a.bundle, encoding="utf-8") as f:
        bundle = json.load(f)
    mk = MAKERS.get(a.type)
    if mk is None:
        sys.exit(f"make-spec 暂不支持 {a.type}（已支持：{', '.join(MAKERS)}）")
    data = mk(bundle)
    if not data:
        sys.exit(f"bundle 里没有可用的 {a.type} 数据（请确认 CSV 导出包含对应报表）")
    sp = spec_mod.Spec(
        type=a.type,
        title=a.title or DEFAULT_TITLE.get(a.type, ""),
        subtitle=subtitle_for(a.type),
        data=data,
        meta={"source": a.bundle, "name": a.name or a.title},
    )
    sp.dump(a.out)
    print(f"→ {a.out}")


def subtitle_for(t):
    return DEFAULT_SUBTITLE.get(t, "")


def cmd_render(a):
    sp = spec_mod.Spec.load(a.spec)
    sp.validate()
    html = render(sp)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"→ {a.out}  ({len(html)/1024:.1f} KB)")


def cmd_check(a):
    sp = spec_mod.Spec.load(a.spec)
    sp.validate()
    geo = sp.meta.get("geometry")
    if geo:
        err = spec_mod.check_width_ratio([(g["width"], g["value"]) for g in geo])
        print(f"conservation OK；尺子测试误差 = {err*100:.4f}%")
    else:
        print("spec 校验通过（未提供 meta.geometry，跳过渲染后的尺子测试）")


def main(argv=None):
    p = argparse.ArgumentParser(prog="fincharts", description="A 股三张报表 → 单文件 HTML")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build-data", help="iFinD F9 CSV → bundle.json")
    b.add_argument("dir"); b.add_argument("-o", "--out", required=True)
    b.set_defaults(func=cmd_build_data)

    m = sub.add_parser("make-spec", help="bundle.json → spec.json")
    m.add_argument("type", choices=sorted(set(list(RENDERERS) + ["sankey", "matrix"])))
    m.add_argument("bundle"); m.add_argument("-o", "--out", required=True)
    m.add_argument("--title", default="")
    m.add_argument("--name", default="", help="公司名（用于页脚/来源说明）")
    m.set_defaults(func=cmd_make_spec)

    r = sub.add_parser("render", help="spec.json → HTML")
    r.add_argument("spec"); r.add_argument("-o", "--out", required=True)
    r.set_defaults(func=cmd_render)

    c = sub.add_parser("check", help="spec 校验")
    c.add_argument("spec")
    c.set_defaults(func=cmd_check)

    a = p.parse_args(argv)
    a.func(a)


if __name__ == "__main__":
    main()
