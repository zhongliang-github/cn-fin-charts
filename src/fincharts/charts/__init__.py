"""图表渲染器与 make-spec 构造器。"""

from .cashflow import render as render_cashflow  # noqa: F401
from .balance import render as render_balance, make_view as balance_view  # noqa: F401

RENDERERS = {
    "cashflow": render_cashflow,
    "balance": render_balance,
}

# make-spec <type> 的数据构造器：bundle -> spec.data
MAKERS = {
    # cashflow 的视图在 build.py 里已经算好（bundle.cashflow_view），这里透传
    "cashflow": lambda bundle: bundle.get("cashflow_view") or {},
    "balance": balance_view,
}


def render(spec):
    """按 spec.type 分发；未实现的类型给出明确提示。"""
    fn = RENDERERS.get(spec.type)
    if fn is None:
        raise NotImplementedError(
            f"{spec.type} 尚未实现（目前支持：{', '.join(RENDERERS)}）"
        )
    return fn(spec)
