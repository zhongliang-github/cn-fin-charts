"""配色与排版：一套主题贯穿四张图。"""
from dataclasses import dataclass, field


@dataclass
class Theme:
    # 结构色（只区分类别，不表示大小）
    blue: str = "#1b4f8a"
    blue2: str = "#2f6fd0"
    blue3: str = "#4e96d6"
    blue4: str = "#7fb3e6"
    teal: str = "#63bdcb"
    gold: str = "#dcb14b"
    red: str = "#b8422f"
    red2: str = "#cf6a4f"
    red3: str = "#e2907a"
    grey: str = "#8a9bb0"
    grey2: str = "#c9d2dc"
    ink: str = "#16202e"
    ink2: str = "#4d5b6b"
    ink3: str = "#5f6a77"
    line: str = "#e3e7ec"
    line2: str = "#cfd6de"
    bg: str = "#f6f5f2"

    # 语义：A 股习惯，红涨绿跌
    up: str = "#b8422f"
    down: str = "#1f6b52"

    # 不透明度下限：低于 0.75 屏幕上看会"发灰"
    opacity_inactive: float = 0.8
    opacity_active: float = 1.0

    font: str = ('-apple-system,BlinkMacSystemFont,"PingFang SC",'
                 '"Hiragino Sans GB",sans-serif')

    def css_vars(self) -> str:
        return (f"--ink:{self.ink};--ink2:{self.ink2};--ink3:{self.ink3};"
                f"--line:{self.line};--line2:{self.line2};--bg:{self.bg};"
                f"--up:{self.up};--dn:{self.down};--blue:{self.blue};")


DEFAULT_THEME = Theme()
