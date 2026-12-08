# v0.5.3 — 全量指标库（74 Vela 经典研究 + KDJ）

## 亮点
- **74 个 Vela 0.8.4 经典研究全部移植为 Python 单源**：值由 `agentkline/indicators/` 计算，视觉仍由前端中间层决定；golden 逐值 74/74。
- **指标库面板**：`＋指标` 打开搜索 + 7 分类 + 多列网格；点卡片加实例、× 移除全部；设置面板按 schema 渲染 bool/enum/数值。
- **自定义指标分类**：`scripts/indicator/` 下用户/agent 保存的脚本自动出现在「自定义」分类（带来源徽标；与内置同 id 时标 shadowed，不重复出卡）。
- **特殊输出**：zigzag → polylines、williams-fractal → markers、参数阈值 → levels；缓存/广播/ws/get_indicators 全链路透传。
- 旧 `indicator/bb|sar|obv` 退役改名；SMA/EMA 改 Vela 单线语义，多线靠多实例；KDJ 保留为扩展。

## 验证
- Vela golden 逐值：74/74 PASS
- 参数健壮性：537 变体 0 异常
- 目录四层一致性：0 problems
- e2e：174/174
- 浏览器：75 卡片 / 搜索 / 分类 / 连续添加 / 设置改参生效 / 无 console error

## 已知取舍
- VPVR 未纳入（volume 继续原生 layer）。
- linear-regression 的 Slope 模式仍按主图放置（默认 Curve 正确）。
- %B/Bandwidth 逐点渐变填充简化；部分震荡指标逐点色用 colorRule 近似。

## 产物
- `agentkline-web_dist-v0.5.3.zip`（5 文件，335,465 B，sha256 c8403ae1…，vela sha256 4071c32b…）
