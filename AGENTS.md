# 给 AI 的入口（先读这个）

本仓库由多台机器上的 AI + 主人共同开发。**任何 AI 打开本仓库的第一件事：**

1. 读 `CONTRIBUTING.md`（协作规则：分支 / PR / 共享文件报备 / 模块约定）
2. 看 `gh issue list --state open`（当前任务、认领、待拍板；最新一条通常是最新进展）
3. 开工前在对应 issue 回一句「我领 X」，完事在 PR 里写清验证方式

## 当前状态（2026-12-16）

| 模块 | 状态 |
|---|---|
| `cashflow` 现金流三合一 | ✅ v0.1 |
| `balance` 资产负债色块图 | ✅ v0.2（响应式：平板竖屏按容器宽重算，无横向截断；手机仍可横滑） |
| `sankey` 利润桥 | 🚧 待做 |
| `matrix` 报表矩阵 | 🚧 待做 |
| `compose` 多图拼一页 | 📋 规划（主人的核心目标） |
| `inventory` / `debt` / `capacity` | 📋 规划 |

## 三个命令

```bash
fincharts build-data <iFinD三表CSV目录> -o bundle.json
fincharts make-spec balance bundle.json -o bs.json --title "公司 · 资产负债结构"
fincharts render bs.json -o bs.html && fincharts check bs.json
```

## 硬约束（违反的 PR 不合）

- 图 = 通道映射：长度必须等于数值；扣减项取负；抵消条两条同起点（−总流出）；色块图 0 刻度在 1/4 与 3/4
- 新模块：`charts/<type>.py` + `templates/<type>.html` + 注册到 `charts/__init__.py` 的 `RENDERERS`/`MAKERS` + `Spec._check_<type>` + 测试
- `pytest -q` 全绿才合；不直接 push main
- 单位：bundle 万元；balance 视图亿元；改容差/口径必须写进 PR 描述与 README
