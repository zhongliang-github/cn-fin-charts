"""命令行入口。"""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import spec as spec_mod
from .charts import render


def cmd_build_data(a):
    from .build import build_from_ifind
    bundle = build_from_ifind(a.dir)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(bundle, f, ensure_ascii=False)
    print(f"→ {a.out}")


def cmd_make_spec(a):
    with open(a.bundle, encoding="utf-8") as f:
        bundle = json.load(f)
    if a.type == "cashflow":
        sp = spec_mod.Spec(
            type="cashflow",
            title=a.title or "现金流量表",
            subtitle="三类活动各自一张表：流入流出同起点，重叠即抵消",
            data=bundle.get("cashflow_view", {}),
            meta={"source": a.bundle},
        )
        if not sp.data:
            sys.exit("bundle 里没有 cashflow_view，请先跑 build-data（带 --with-views）")
        sp.dump(a.out)
        print(f"→ {a.out}")
    else:
        sys.exit(f"make-spec 暂不支持 {a.type}")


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
        print("conservation OK（未提供 meta.geometry，跳过尺子测试）")


def main(argv=None):
    p = argparse.ArgumentParser(prog="fincharts", description="A 股三张报表 → 单文件 HTML")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build-data", help="iFinD F9 CSV → bundle.json")
    b.add_argument("dir"); b.add_argument("-o", "--out", required=True)
    b.add_argument("--with-views", action="store_true", help="同时生成现金流三合一的 cashflow_view")
    b.set_defaults(func=cmd_build_data)

    m = sub.add_parser("make-spec", help="bundle.json → spec.json")
    m.add_argument("type", choices=["cashflow", "sankey", "balance", "matrix"])
    m.add_argument("bundle"); m.add_argument("-o", "--out", required=True)
    m.add_argument("--title", default="")
    m.set_defaults(func=cmd_make_spec)

    r = sub.add_parser("render", help="spec.json → HTML")
    r.add_argument("spec"); r.add_argument("-o", "--out", required=True)
    r.set_defaults(func=cmd_render)

    c = sub.add_parser("check", help="几何自检")
    c.add_argument("spec")
    c.set_defaults(func=cmd_check)

    a = p.parse_args(argv)
    a.func(a)


if __name__ == "__main__":
    main()