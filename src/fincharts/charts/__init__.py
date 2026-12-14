"""图表渲染器。"""

from .cashflow import render as render_cashflow  # noqa: F401

RENDERERS = {
    "cashflow": render_cashflow,
}


def render(spec):
    """按 spec.type 分发；未实现的类型给出明确提示。"""
    fn = RENDERERS.get(spec.type)
    if fn is None:
        raise NotImplementedError(
            f"{spec.type} 尚未实现（v0.1 先支持 cashflow）。"
            f" 已支持：{', '.join(RENDERERS)}"
        )
    return fn(spec)
