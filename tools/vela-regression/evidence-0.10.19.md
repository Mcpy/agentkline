# Vela 0.10.19 升级回归存证（0.7.4）

- 日期：2026-11-26
- 版本：`@luxalgo/vela` **0.10.4 → 0.10.19**（npm latest，2026-11-24 发布；跨 0.10.5–0.10.19 共 15 个发布）
- 升级前快照：`agentkline-private/snapshots/0.7.4-prevela-20261126-2259.tar.gz`
  - tar sha256 `c4ac3f4f83f81a240349b8f29e4d786e12fe5d2b94571360d0ff43926f235244`

## 1. 版本与校验

| 项 | 值 |
|---|---|
| Vela | `@luxalgo/vela` **0.10.19** |
| min bundle | `frontend/vendor/assets/vela.global.min.js` |
| sha256 | `3f653da7a958e8ebfb62302610ded61a5854f2f67616c4a66ad524d4c574d36c` |
| 体积 | 1,415,155 B（0.10.4：1,318,296 B；≤2 MB 软线） |
| 回归包 | `tools/vela-regression/package`（package.json 0.10.19） |
| 中文包 | `frontend/src/locales/vela_zh_hans.js` 已按 0.10.19 `dist/locales/zh-Hans.js` 重新 vendored |
| 指标目录 | 76 → **103**（102 Vela 经典 + KDJ） |

## 2. 0.10.19 带来的可用变化

- **29 个新指标**：0.10.9 的 25 个（Median/Typical/Average Price、Momentum、MA Channel、Standard Error Bands、Volatility Index、Net Volume、Accelerator Oscillator、ASI、RCI、Majority Rule、A/D、Trend Strength Index、Chop Zone、Standard Error、Volatility O-H-L-C、Volatility Zero Trend、7 个均线研究）+ 0.10.15 的 Ichimoku Cloud、Correlation Coefficient、Correlation - Log、Volatility Close-to-Close。
- 品种对比叠加、百分比坐标、指标值/名标签、全屏、自由平移、tick 周期、3 种新图表样式、约 3 倍线条性能。
- 破坏性变更：**画线同步改为仅同品种**（0.10.14）；指标值/名标签上游默认开（0.10.18）。

## 3. 本版改动清单

1. **bundle**：`frontend/vendor/assets/vela.global.min.js` + `.sha256` 换 0.10.19；`frontend && npm run build` 通过。
2. **回归包**：`tools/vela-regression/package` 整体换 0.10.19 dist。
3. **中文包**：`vela_zh_hans.js` 按 0.10.19 重新 vendored（0.10.10/0.10.11 修了 0.10.9 新指标的 19 语翻译）。
4. **指标目录**：`tools/gen_indicator_spec.mjs` 补 27 个新 type 的分组/中文名，并过滤 `symbol` 型输入；
   - 排除 `correlation-coefficient` / `correlation-log`（需第二标的序列，留 0.7.8 多标的）；
   - 排除 `compare`（品种对比 layer，同 volume/vpvr，不属可计算研究）。
5. **Python 单源移植**：27 个新指标进 `agentkline/indicators/{averages,bands,oscillators,volatility,volume,overlay}.py`，golden 逐值对齐。
6. **VWAP 动态线名**：0.7.3 遗留的 `Upper Band #{n}` 不一致修复——
   - `compare.py` 展开 `#{n}` 模板（用 golden title.values）；
   - `overlay.py` 线名按 Vela 渲染口径输出 `Upper Band 1` / `Lower Band 1`；
   - `gen_indicator_visuals.mjs` 增加 `titleOf()` 展开字典型 title，重生成 `frontend/src/indicator_visuals.js`。
7. **指标值/名标签**：适配层显式 `priceScale.indicatorValueLabels=false / indicatorNameLabels=false`，保持 0.7.3 价格轴观感（0.10.18 上游默认开）；用户可在图表设置里手动打开。
8. **p10 交互驱动固化**：新增 `tools/vela-regression/run_p10.py`，按 `__P10_PHASE` 协议代劳 hover/click/gear/shot。
9. **新验收工具**：`tools/test_drawing_sync.py`（D1–D6 画线同步用例，临时实例）。
10. **计数/文档同步**：README、README_zh-CN、API 文档、e2e/ui_smoke 的 76→103、75→102、0.10.4→0.10.19。

## 4. 回归结果（2026-11-26）

| 项 | 结果 |
|---|---|
| p1–p8 | PASS（p1 主图叠加+副图+填充、p2 WS 全链路、p3 画线 CRUD/序列化、p4 marks 两案、p5 bundle 12/12 覆盖 1382K、p6 零引擎全功能、p7 四点补验、p8 bands/circles） |
| p9 | PARTIAL（A1/A2 为 `addNativeIndicator(type,{id,title})` 已知限制；B1/B2 PASS，与 0.10.4 同口径） |
| p10 | **PASS A–G**（工具栏改点组箭头展开 17 项、交互放置、设置面板、撤销、中文文本） |
| 指标 golden | **102 / 102 PASS**（含 27 个新指标；VWAP 动态线名已修） |
| UI smoke | **32 / 32**（不再依赖 `/tmp/syslibs`，系统库已装） |
| API e2e | **238 / 238**（临时实例 18765/18766） |
| 单元/恢复 | paper 53、paper 0.7.2 27、recovery 18、marketdata 16、store 36、backtest OK |
| 画线同步 D1–D6 | **6 / 6**（同品种跨周期、异品种隔离、多端同步、切板无重复、批量、撤销栈） |

## 5. 已知限制 / 未采纳

- p9 A1/A2（native indicator 传入 id 不生效）为上游已知限制，0.10.4 起同口径，不影响功能（前端用自管 id）。
- tick 周期（`nT`）与 0.7 的 15s settle 口径冲突，不采纳。
- 对比叠加 / 百分比坐标 / 指标值标签 / 全屏 / 自由平移暂不开放 UI 开关，仅登记能力，留给 0.7.x 后续批次。
- 相关性两个指标依赖第二标的序列，随 0.7.8 多标的实现。

## 6. 回退

任一下述情况回滚整包：p1–p10 出现不可修红、golden 大面积不过、UI smoke 关键项失败。
回滚 = 恢复快照 tar 的 `frontend/vendor/assets/vela.global.min.js` + `tools/vela-regression/package`，重建前端；指标目录/Spec 随 tar 一起回退。
