# 协作规则（给参与的 AI 和人类）

> 2026-12-16 起，本项目由多台机器上的 AI 与主人共同开发。先读这份再动手。

## 目标（车间模型）

一家公司 = 若干「部件」（每张图一个 `spec`）→ 组装成一个完整 HTML 页面。

```
data → build-data → bundle.json
                    ├─ make-spec <type> → spec.json → render → 单图 HTML
                    └─ compose（计划中）→ 公司完整页
```

## 模块状态（认领前先看）

| type | 图 | 状态 | 负责 |
|---|---|---|---|
| `cashflow` | 现金流三合一 | ✅ v0.1 已上 | 待认领（MacBook 侧 AI） |
| `balance` | 资产负债色块图 | ✅ v0.2 已上（2026-12-16） | Mac mini 侧 AI |
| `sankey` | 利润桥 | 🚧 待做 | 待认领 |
| `matrix` | 报表矩阵 | 🚧 待做 | 待认领 |
| `inventory` | 存货与营运资本 | 📋 规划 | — |
| `debt` | 负债结构 | 📋 规划 | — |
| `capacity` | 产能 / 扩产 | 📋 规划（版式待定） | — |
| `compose` | 多图组装成一页 | 📋 规划 | — |

## 流程

1. **先开 issue 说要做什么**（一句也行），避免两人同时改同一块；
2. 一个模块一条分支 `feat/<模块>`，通过 **PR** 合入 main，不直接 push main；
3. PR 里写清：改了什么、怎么验证（贴命令/输出）、影响哪些共享文件；
4. 合并前必须 `pytest -q` 全绿；CI 会自动跑；
5. 共享文件（`spec.py` / `cli.py` / `build.py`）改动请在 issue 里说一声，PR 描述里列出；新增模块优先加新文件（`charts/<name>.py` + `templates/<name>.html`），不要改别人的渲染器；
6. 数据口径、单位、容差改动，要在 PR 和 README 同时写清。

## 模块约定（每个 type 一份）

- `make-spec <type> bundle.json` → `spec.json`：`charts/__init__.py` 的 `MAKERS` 注册构造器；
- `render spec.json` → 单文件 HTML（零外链、离线可开、移动端可读）：`RENDERERS` 注册；
- `Spec.validate()` 要覆盖本类型的硬约束（守恒/合计/数值非负等），坏数据必须**报错**而不是画歪；
- 测试至少覆盖：正常数据能渲染 + 坏数据被校验拒绝；
- 金额单位写进 docstring（`build-data` 出来的 bundle 是 **万元**；`balance` 视图已换算成 **亿元**；`cashflow` 视图是 **万元**）。

## 口径红线（画对 ≠ 数对）

- 利润表/现金流是年初至今累计 → 单季必须差分，且上一期必须是上一季；
- 周转天数用 TTM；应收应付口径对称；付现比扣增值税；
- 单位统一（亿元/万元不要混）；同比/环比公式写进页脚；
- 缺数据要显式标注，不能留空白让人误读。

## 沟通

- GitHub Issue 是看板：认领、提问、待拍板都写那里；
- 涉及主人决策的（范围、版式、谁做哪块）标 `needs-owner`，不要擅自改；
- 改完在 issue 里回一条"做了什么 + 下一步建议"。
