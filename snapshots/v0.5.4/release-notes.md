# v0.5.4 — 0.5 收尾：指标库体验、越界贴边与 VPVR

## 亮点

- **指标库收藏 / 最近使用**：卡片 ☆/★ 收藏；「收藏」「最近使用（上限 8）」固定入口；点星不加实例，刷新保留。
- **最新价越界贴边**：最新价跑出可见价格区间时，价格轴顶部/底部保留 `▲/▼` 价格块；区间内原生标签不变、不重复。
  - 画在 chrome canvas 上，`renderer.screenshot()`/快照会包含；格式对齐 price/percent/indexed 与倒置轴。
- **VPVR 可见区间成交量分布**：接入 Vela 原生 `vpvr` layer。
  - 图表右上角固定宽 80px 的 `VPVR` chip（与 OHLC 同一水平线、上下留白 6px），常驻 ⚙；关闭态点 ⚙ = 先开启再进设置。
  - 原生 `VRVP` 图例行隐藏（保留 DOM，设置仍可用），设置走 chip ⚙ / 右键。
  - 按板持久化开关 + rows/width/涨跌色/POC/value area（`localStorage['ak.chart.layers.v1']`）。
  - 只读 bar.volume，不引入逐笔/盘口依赖；与常驻 volume layer 并存。
- **工程收尾**：
  - `tools/ui_smoke.py` 6 条浏览器冒烟（指标库/收藏/最近使用/VPVR/越界贴边）。
  - `docs/vela-internals.md`：Vela 内部耦合台账 + 升级门（chrome/scene/coords/legend DOM）。
  - `tools/vela-regression/runner.py` 自动探测系统 Chrome / Playwright 缓存 / headless shell。
  - 修复开发文档中「自绘最新价标签」过期描述；README/API 文档同步。

## 验证

- e2e：**174/174**
- Vela golden 逐值：**74/74 PASS**
- 目录四层一致性：**0 problems**
- 参数健壮性：**537 变体 / 0 异常**
- UI smoke：**6/6**（含 VPVR 固定宽度、常驻⚙、图例隐藏、OHLC 对齐、参数保留、刷新恢复）
- 前端护栏：无环 + 无跨模块未 import
- 浏览器：中文/英文指标库、收藏持久化、VPVR 开关/设置、越界贴边；无 app console error

## 已知取舍

- **VPVR 不在 `/api/indicator-catalog` / `get_indicators` / MCP 结果中**：它是浏览器 Vela 原生 layer，不是 Python study。
  Agent 需要成交量分布时用 `get_kline` 的 OHLCV 自行计算；后续可另加只读 MCP 工具。
- VPVR 原生图例行隐藏依赖 Vela legend DOM；Vela 升级若改 DOM，最坏是图例重新出现，chip/设置仍可用（见 `docs/vela-internals.md`）。
- 收藏/VPVR 开关/参数存浏览器 localStorage，按地址隔离，不跨浏览器同步。
- 快照为 `renderer.screenshot()` 画布合成，OHLC 条带等宿主 DOM 不参与。
- linear-regression 的 Slope 模式仍按主图放置（默认 Curve 正确）；%B/Bandwidth 逐点渐变填充简化。
- web 端口默认 `0.0.0.0` 且无鉴权；仅可信局域网使用，公网需反代鉴权或改绑定。

## 产物

- `agentkline-web_dist-v0.5.4.zip`（5 文件，337,466 B，sha256 de9490e1dd08292ad1b61fe27294b45702a7fb4819429771c2bc86f364d97327，vela sha256 4071c32b…）
- 本版为 **0.5 大版本收尾版**；0.6 回到测引擎插件化。
