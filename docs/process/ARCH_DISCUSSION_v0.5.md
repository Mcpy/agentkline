# AgentKline 0.5 架构讨论笔记（Vela 换底与图表层重构）

> **定位**：讨论记录（非正式需求）。讨论进行中，随时增删改；终态收口后重梳为正式《0.5 需求与改动点》文档（同款纪律：终态为准、演化留痕、❌ 项禁复活）。
> **⚠️ PoC 门（2026-10-01 用户裁定，最高纪律）**：PoC 六点（§7）是**唯一决策门**——PoC 过了才有价值换 Vela 进行下一步；PoC 不过，本笔记的一切调研/映射/盘点/版本重排**全部作废（空谈）**，0.5 存在本身悬于 PoC。本笔记所有内容的性质=**待验证假设**，不是既定事实；任何后续会话不得把 §1–§6 当作"已决定换 Vela"的依据。
>
> **来源**：2026-10-01 用户发现 LuxAlgo/Vela 开题。前置档案=《ARCH_DISCUSSION_v0.6.md》（原 0.5，九节全 ✅——2026-10-01 版本重排平移为 0.6）+《v0.6-需求与改动点.md》（原 0.5 施工单）+《v0.4-需求与改动点.md》（0.4 已实施完成）。
> **版本重排（2026-10-01 用户裁定）**：原 0.5（回测引擎插件化）→ **0.6**；新 0.5 = **Vela 换底**（图表层 LWC→Vela）。硬理由：旧底铺新功能=最贵返工模式（六件套会在 LWC 做一遍换 Vela 又做一遍），先换底 0.6 六件套直接长在 Vela 上省一遍工。

---

## 1. Vela 画像（✅ 2026-10-01 调研实证）

- **LuxAlgo/Vela**：TradingView 指标大厂 LuxAlgo 自家商业平台的图表引擎，2026-09-03 开源（752⭐/595 commits/一月活跃）；定位 "the charting library for the agentic era"；
- 构成：headless core（数据模型/画线/providers/渲染）+ workspace（完整图表应用：多图网格/sync groups/对象树/快捷键/统一状态文档）+ ui 套件（Zag.js 组件）+ plugin SDK（图表类型/渲染层/原生指标）；
- **架构同构**：每层（providers/scripting engines/renderers）插公开 port 可换+能力声明——与我们"引擎出秤我们出铭牌"插件宿主哲学同款设计语言；
- 技术栈：TypeScript npm 包 `@luxalgo/vela`，另有**浏览器 bundle**（`vela.global.min.js` script 标签用，不强迁构建链）。

## 2. 能力映射（我们的需求 → Vela API，✅ 实证自 API Reference）

| 我们的需求 | Vela API | 状态 |
|-----------|----------|------|
| 0.4 画线系统 add_drawing/delete_drawing | `drawings.add(type)` 程序化创建+remove/update/lock/show | ✅ 直接映射 |
| 0.4 画图扩展池（鼠标交互/拖拽/磁吸/工具栏/undo） | **全套白拿** | ✅✅ **池子大头直接清空** |
| 0.4 set_markers（AI 划线族） | `marks.add()`：glyph+group 聚簇+**popup content（reason 通道的 UI）**+mark:click | ✅ 直接映射 |
| set_view_range（AI 运镜） | `setVisibleRange/panBy/viewport:changed` | ✅ |
| 归因 walk-through"现场重演" | **`chart.replay`**：逐 bar 回放+tick 级重演+多图同步 replay | ✅✅ 意外神兵 |
| 一标的一板切标 | `setMarket` 原地切（画线/指标/订阅全存活）+market:changed | ✅ |
| 数据=后端 WS | `deps.dataFeed` 整层替换（providers 一个不用） | ✅ |
| 0.6 六件套（equity 子图/持仓带/underwater/统计卡） | `registerRendererLayer` 自定义渲染层（完整坐标系） | ✅（equity 副图 API 面=PoC 第一验证点） |
| 持久化白名单 | `drawings.toJSON/fromJSON`（versioned DrawingsDocument）+workspace getState/applyState | ✅ |
| 多周期联动 | workspace sync groups+ghost crosshair | ✅ |

## 3. 风险与对策（用户关注"API 未稳"，✅ 拆解定案）

- 官方原文："The API is still stabilizing...pin a source revision"——API=三层面：**类/方法/事件 payload 面**、**数据模型面**（DrawingsDocument/state 文档格式）、**行为语义**（事件时序/replay 语义）；
- 对策三件套：**薄适配层**（画板应用层不直接摸 Vela API，全经 vela_adapter 一个文件——升级成本=改一个文件）+**锁精确版本号**+版本化文档素养兜底（它 versioned 设计+CHANGELOG，破坏性变化大概率带迁移路径）；
- 风险实质=升级适配成本，非"用不了"（LWC 同样锁版本用）。

## 4. 脚本/资产盘点（✅ 用户问存废，定案：后端三类脚本一个不废）

| 咱们的资产 | 归宿 | 说明 |
|-----------|------|------|
| 数据源脚本（ccxt/csv/mock/fixed_data/quotes） | ✅ 全保留 | 后端生态位；Vela 自带 3 个前端 provider（Binance/Coinbase/Hyperliquid）**一个不用**，走 dataFeed 注入后端 WS 流 |
| 指标脚本（recipe/blob+PARAMS/IDENTITY/ast） | ✅ 全保留 | 后端计算资产（可复现/可回测/可被策略引用）；Vela 内置 70+ 图表指标=看图即用糖果**共存不替代**（浏览器内算，策略引用不到口径不可控） |
| 策略脚本（两式契约，0.6 灵魂） | ✅ 全保留 | Vela **无内置策略引擎**；Pine addon 才有（AGPL 不装）；零冲突 |
| 划线/标记（概念+MCP+存储） | 🔄 保留语义换实现 | 工具语义/白名单持久化/MCP 面不变；渲染/交互/序列化换 Vela drawings/marks 承载——**换引擎非淘汰** |
| 画线渲染/鼠标交互代码、LWC marker 代码、LWC 依赖 | ❌ 淘汰 | 换底收益的实质 |
| WS 信封/板/锁模型/身份证卡/雷达/自选栏/周期槽 | ✅ 全保留 | 应用层+后端零改动 |

**一句话**：Vela 只接管"画"这一个环节（渲染+交互），"算"全是咱们的。

## 5. Pine addon 归属（✅ 用户澄清误会+明言不用，钉死）

- **Vela 本体出厂自带**（Apache-2.0，零附加包）：70+ 内置指标/画线 drawings/marks/replay/渲染层 SDK/快捷键/对象树/多图网格/持久化——**不装 addon 全有**；
- **Pine addon（@luxalgo/vela-pinets，AGPL-3.0）唯一提供**：Pine 脚本语言执行（indicator/strategy，主线程+Worker）+broker emulator 图表内策略模拟（每 fill 画交易 marker）——语言运行器，与图表功能不在一层；
- **不装零缺口**：我们所需全为出厂功能；唯一失去=Pine 生态兼容（TV 海量脚本不能贴进来跑）——非需求；
- AGPL 传染链：vela-pinets→pinets runtime 双 AGPL，装即传染前端发行物——与 Apache 主包+GPL 独立仓隔离纪律正冲突。**结论：不装、不看、不惦记**（除非未来真要 Pine 生态，独立仓+单独决策）；
- 顺手收获：它 trades marker 管线细节抄进 0.6 六件套交易标记设计（一 fill 一标/反转单合并 entry/多批 FIFO 平仓合并/订单 id label+comment 覆盖）。

## 6. 版本重排与 0.5 范围（✅ 用户提议小一背书，定案）

| 版本 | 内容 |
|------|------|
| v0.4（✅ 已完成） | 交互画板（一切皆脚本/锁模型/数据面板/雷达） |
| **v0.5（本笔记）** | **Vela 换底**：PoC 六点→薄适配层→图表层 LWC→Vela→0.4 功能全量对齐回归→白拿能力上新（鼠标画线/快捷键/undo/replay）→持久化格式映射→为 0.6 预留（renderer layer/数据直喂/replay 通道） |
| **v0.6（原 0.5 平移）** | 回测引擎插件化六版（0.6.0 向量内核→0.6.5 三引擎对齐），六件套长在 Vela 底上 |

## 7. PoC 六点验证（决策门，待立单）

1. **equity 副图 API**（后端 values 画成副图线的通道——series/pane/自定义层）⭐最关键；
2. `deps.dataFeed` 注入后端 WS 数据流（含实时推送）；
3. 交易标记选型（marks 的 reason popup 实测 vs drawings vs 自定义层）；
4. `drawings.add` 程序化 ↔ add_drawing MCP 映射（含 toJSON 持久化格式）；
5. 浏览器 bundle 集成进原生 JS SPA（无构建链路径）；
6. 适配层边界验证（确认 values 直喂画线不经 scripting engine）。

## 8. 待拍板 / 开放项（✅ 2026-10-03 四账全清，PoC 已过审放行）

- ✅ **PoC 全绿过审（2026-10-03）**：六点全绿无硬伤（P1 死穴=官方通道 registerNativeIndicator+ctx.emit 正面解除），证据抽查实锤，小一审阅通过→**换底放行**；
- ✅ **版本策略=锁契约不锁版本号**：施工单写"兼容基线=0.8.1 API 面"（PoC 映射表=契约）不写版本号；构建用当前版；**回归钩子站岗**（升级时跑 PoC runner 10 分钟，绿用新红修适配层修不绿回退）。~~PoC 遗留⑦"版本锁 0.8.1"作废~~（旧值废弃）；
- ✅ **官方插件兼容性=三类结论**：plugin SDK 类天然兼容已在用（P1 即此口）；ScriptingEngine 类（Pine addon）架构兼容随时可装（接入正交/数据无缝叠我们 dataFeed bars），门槛仅 AGPL 按分发形态决策（自家用可装/分发学 LuxAlgo 隔离双包/SaaS 则 §13）；providers 类与 dataFeed **同图互斥**（warn+no-op）可按 board 粒度分模式；
- ✅ **fork 定性=依赖引用非 fork**：代码不进仓库/只调 API/跟官方演进；fork=应急预案（上游停更才考虑，Apache 允许）；
- ✅ **归因合规=甲案**：`attribution=false` 关水印+自建外壳页脚"Charts by Vela™"（链接 velacharts.dev，用户可见处）——**不可照搬关 TV logo 做法**（LWC 是 Apache 裸无归因义务，Vela 的 NOTICE=Apache §4(d) 许可组成部分）；
- ✅ **0.5 定性=纯底层替换**：图表层 LWC→Vela，应用层（板/锁/身份证卡/雷达/自选栏）与后端零改动。

## 9. 收口清单

- [x] ~~PoC 六点跑通出报告~~ → ✅ 全绿过审（2026-10-03）；
- [x] ~~0.5 版本切分/持久化格式/workspace 用法/交易 marker 选型~~ → ✅ 全清（workspace=headless 自建外壳定案、marker=marks 方案甲定案、版本切分入施工单默认主张）；
- [x] ~~重梳为正式《0.5 需求与改动点》文档~~ → **✅ 2026-10-03 已产出 `docs/process/v0.5-需求与改动点.md`**（Vela 换底施工单：定性/适配层映射契约/数据流/迁移/上新/工程义务/DoD/遗留七条/开放项）。冲突时以正式文档为准，本笔记退位为决议依据与演化留痕档案。
