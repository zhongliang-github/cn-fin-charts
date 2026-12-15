# cn-fin-charts

[![CI](https://github.com/zhongliang-github/cn-fin-charts/actions/workflows/ci.yml/badge.svg)](https://github.com/zhongliang-github/cn-fin-charts/actions/workflows/ci.yml)
[![Pages](https://img.shields.io/badge/demo-online-brightgreen)](https://zhongliang-github.github.io/cn-fin-charts/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue)](pyproject.toml)

> 把 A 股公司的三张报表做成**可交互的单文件 HTML**：利润桥（桑基）、现金流三合一、资产负债色块图、报表矩阵。

🌐 **在线 Demo**：<https://zhongliang-github.github.io/cn-fin-charts/>

[English](#english) | 中文

---

## 它解决什么问题

财报图最难的不是配色，是**几何**：

- 桑基图里每条流带的**宽度必须等于金额**（否则读者算比例会算错）；
- 现金流抵消条的两条必须**从同一个起点**画起，重叠区才是"抵消"；
- 资产负债色块图要**块高＝占比、块长＝变化率**，0 刻度落在 1/4 与 3/4。

这些规则写成文档，AI 每次都要重新理解、经常做错；写进代码，就只对一次。

**cn-fin-charts 把规则变成代码 + 测试**：你只需要给数据，几何由库保证。

## 安装

```bash
pip install cn-fin-charts        # 或
pip install -e ".[dev]"
```

## 三步出图

```bash
# 1) iFinD F9 导出的 CSV → 数据包
fincharts build-data ./财务数据 -o bundle.json

# 2) 数据包 → spec（也可手写/由 AI 生成）
fincharts make-spec cashflow bundle.json -o cf.json --title "航宇科技 · 现金流量表"
fincharts make-spec balance  bundle.json -o bs.json --title "航宇科技 · 资产负债结构"

# 3) spec → 单文件 HTML（零外链，双击可开）
fincharts render cf.json -o 现金流.html
fincharts render bs.json -o 资产负债表.html
fincharts check  bs.json          # spec 校验：两侧合计 = 总资产
```

## 四张图

| type | 图 | 关键几何 | 状态 |
|---|---|---|---|
| `cashflow` | 现金流三合一 | 流入流出同起点（−总流出），重叠即抵消 | ✅ v0.1 |
| `balance` | 资产负债色块图 | 块高＝占比、块长＝变化率、0 刻度 1/4 与 3/4 | ✅ v0.2 |
| `sankey` | 利润桥 | 流带宽度＝金额；每列合计＝上游流入 | 🚧 计划中 |
| `matrix` | 报表矩阵 | 全科目 × 金额/同比/环比/占比 | 🚧 计划中 |

## 自检

```bash
fincharts check spec.json     # spec 校验：守恒/分项合计/两侧合计（渲染后的几何尺子测试待接入）
pytest                        # 库自身测试
```

## Demo

`examples/` 下有可直接跑的样例（数据为公开年报口径的整理值，不含任何机构数据库导出）。

## 许可证

MIT