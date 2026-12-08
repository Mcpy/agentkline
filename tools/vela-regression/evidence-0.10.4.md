# Vela 0.10.4 升级回归存证（0.7.3）

- 日期：2026-11-10（dsh 主机）
- 版本：@luxalgo/vela **0.8.4 → 0.10.4**（npm 发布 2026-11-10；跨 0.8.5 / 0.9.x / 0.10.x 共 20 个发布）
- sha256（min）：`3525e72473a8e45d22d0347238267e17c2f309561ca03cbe063223af601c7160`
  - `frontend/vendor/assets/vela.global.min.js`、`tools/vela-regression/package/dist/vela.global.min.js` 两处一致
- 体积：min **1,318,296 B / 1287 KiB**（0.8.4 为 1,043,818 B；仍 ≤ 2 MB 软线）
- 备份：`/tmp/ak-backup-0.7.3-prevela-20261110-2158.tar.gz`（0.8.4 前端/指标/回归/文档）
- 落地：2026-11-10 22:05 live 8765/8766 重启到 0.7.3 + Vela 0.10.4；paper 会话 `pp_0ac2ee43fb` 自动恢复，`paper_audit` 1388 events / 663 decisions / 24 fills 全绿。

## 0.10.4 带来的可用变化

- **中文图表界面**：`registerLocale(zh-Hans)` + `locale:'zh-Hans'`，图表设置/菜单/画线工具/图例全部中文；英文界面仍走默认。
- **pane 高度公开 API**：`chart.panes.setHeightWeight(id, weight)` 取代 `p.heightWeight = ...`。
- **指标目录**：`linear-regression` 拆为 `lsma`（默认 Length 25，主图）与 `linear-regression-slope`（默认 Length 100，副图 + 零轴）。
- **画线**：矩形 8 向手柄、设置面板贴工具栏、对象树空组；flyout 改为点组箭头展开（旧版是悬停）。
- **主题/CSS**：UI kit 拆包、token 改为 `data-vela-theme` 样式规则；自定义 CSS 仍可覆盖。

## 回归结果

| 项 | 结果 | 备注 |
|---|---|---|
| p1 values 直喂 | PASS | 主图叠加、独立副图、underwater 填充、pane inspect、缩放联动 |
| p2 自定义 dataFeed | PASS | load 500 / subscribe / WS 501–504 / onBars 重算 |
| p3 画线 CRUD | PASS | 5 类型、toJSON/fromJSON 无损、事件 |
| p4 标记 | PASS | marks 7、MarkerSeries、聚簇 |
| p5 bundle 集成 | PASS | 12/12 API，global bundle 仍含画线/标记 |
| p6 架构边界 | PASS | 零引擎、Apache-2.0、无 AGPL |
| p7 补验 | PASS | attribution / viewport / setMarket / isGroupVisible |
| p8 emit 视觉口 | PASS | bands(fill) + circles |
| p9 每实例组 | PARTIAL（预期） | A1/A2 仍为 `addNativeIndicator(type,{id,title})` 不生效；B1 priceLines / B2 隐藏 anchor 填充 PASS |
| p10 原生画线 | **PASS A–G** | flyout 改为点 `Lines — more` 后展开 17 项；交互放置、设置、撤销、中文文本全绿 |
| API e2e | **238 / 238** | 临时 8875/8876；含 0.7.x 模拟盘/审计 |
| UI smoke | **32 / 32** | 0.7.3 起临时实例补 `PYTHONPATH`，`ak-engine` 子进程可发现 builtin 引擎；0.8.4 与 0.10.4 均全绿 |

## App 画线联动手动验收

- 中文界面下点 `.vela-dtb` 的 Lines 箭头（cell 命中）→ flyout 17 项 → Trend Line → 图上两次点击。
- `window.__ak.drawings()` 与 `GET /api/drawings` 同步出现 1 条 `trendline`（`anchors=2`），无 console error。
- 注：0.10 的箭头 button 自身 `pointer-events:none`，点击由父 `.vela-dtb-cell` 命中；Playwright 直接点 button 会被 actionability 拦截，真实鼠标坐标点击正常。

## 中文图表手动验收

- `?lang=zh` 打开后 `c.i18n.locale = zh-Hans`。
- **0.10.4 的 drawing toolbar 在构造期缓存英文 label**：只传 `locale` 选项时，图表设置已是中文，但画线 flyout 仍显示 `LINES / Trend Line / Horizontal Line`。
  适配层在 `new Vela(...)` 后显式调用 `chart.setLocale(chartLocale)`，触发 `drawings.relocalize()`；fresh load 再验收 flyout 为 `线条 / 趋势线 / 水平线 / 射线 …`。
- `renderer.openSettings('chart')` 面板文本：`图表设置 / 品种 / 坐标与线条 / 画布 / 事件 / 图表类型 / 还原默认`。
- 无 console error（仅 WebGL `ReadPixels` warning）。

## 指标一致性

- 用 0.10.4 bundle 重新生成 `tools/indicator_port/golden.json`。
- `lsma` / `linear-regression-slope` 与 Python 单源逐值一致（400 根 fixture，diff=0）。
- 原有 75 项中 74 项 PASS；`vwap` 仅动态线名从 `Upper Band #1` 变为 `Upper Band #{n}`，公式未变。
- `tools/indicator_port/check_catalog.py`：`catalog=76 scripts=86 registry=76 problems=0`。

## 集成改动

1. `frontend/vendor/assets/vela.global.min.js` → 0.10.4，更新 `.sha256`。
2. `frontend/src/vela_adapter.js`
   - `locale: _chartLocale()`（中文注册 `zh-Hans` 包）。
   - `_layoutPanesNow` 优先 `chart.panes.setHeightWeight()`，0.8.x 回退 `p.heightWeight`。
3. `frontend/src/locales/vela_zh_hans.js`（vendored locale pack，Apache-2.0）。
4. 指标目录 75 → 76：新增 `lsma` / `linear-regression-slope`；旧 `linear-regression` 脚本保留为兼容，不再出卡。
5. `tools/vela-regression/package` 换 0.10.4；`VERSION.md` 更新。

## 待办

- 0.7.3 门禁冻结前仍需：网络预算 6h 预跑、审计增量/批量性能、项目清洁/私有实例。
- 0.7.3 未发布；public 仍 v0.7.2。
