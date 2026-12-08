# AgentKline 0.6 架构讨论笔记（回测引擎与结果可视化）

> **定位**：讨论记录（非正式需求）。讨论进行中，随时增删改；终态收口后重梳为正式《0.6 需求与改动点》文档（承接 v0.4 施工单同款纪律：终态为准、演化留痕、❌ 项禁复活）。
> **来源**：2026-09-18 用户开题。前置档案=《ARCH_DISCUSSION_v0.4.md》（十一节全 ✅）+《v0.4-需求与改动点.md》（施工单）。
> **用户开题原话定调**：「0.6 主要是**回测结果可视化呈现与人与 AI 合作分析**」——引擎是手段，呈现与协作分析才是目的。

---

## 1. 总定位（✅ 共识 2026-09-18）

**0.6 = 把现场变成实验台，让 AI 当复盘讲演者。** 不做"又一个回测平台"（backtrader/vectorbt/qlib 成堆），做**回测结果的现场呈现 + AI 归因叙事**——这是空位，且是 AgentKline 主场。产品原型= v0.3.1 手工 loss_demo 演示板的自动化版本：亏损单自动打标 → 运镜重走 → AI 边走边讲。

**0.4 埋桩兑现表（收账不是开荒）：**

| 0.4 埋的桩 | 0.6 兑现时 |
|------------|-----------|
| R1 strategy kind 占位（main(params,ohlcv)→trades/equity/markers） | 回测引擎契约现成，转正即可 |
| run_script 窄身"无状态执行器" | "跑完先看结果、再决定上图"通道 |
| blob 实例（结论层自由） | equity/交易点=天然 blob |
| walkthrough 三件套 | 归因叙事运镜语言 |
| 数据家族脚本（参数分片） | 样本内/样本外分段回测机制 |
| 一标的一板 | 实验台语义：一板=一标的全部实验现场 |
| 护栏 max_bars=50000 | 回测窗口受控（config 可调） |

---

## 2. 引擎选型（🔴 前置议题，用户 2026-09-18 提请，先于边界）

> 用户主张：**尽量不自研**，市面开源回测引擎这么多，能满足需求就直接用。小一认同顺序（选型先于边界——选型还决定策略契约形状），但实测后发现"合身的内核"比想象少。

### 2.1 许可证实测（09-18 网络核实，AgentKline 自身=Apache-2.0 见 pyproject.toml:11）

| 候选 | 许可证 | 对 Apache 分发 | 判定 |
|------|--------|----------------|------|
| backtrader | GPL-3.0 | 硬传染（并入即全项目转 GPL） | ❌ 出局（仅可开发期对照） |
| backtesting.py | AGPL-3.0 | 更狠（网络服务也算分发） | ❌ 出局 |
| vectorbt 社区版 | Commons Clause（非自由+核心 portfolio 在商业 PRO） | 灰色+功能腰斩 | ⚠️ 高风险 |
| nautilus_trader | LGPL-3.0（Rust 核心） | ✅ 可并存 | ⚠️ 工程重量失衡（平台级，杀鸡用牛刀） |

**结论**：许可证干净×适配轻量的组合几乎不存在——最强两个被许可堵死，最干净的一个是重平台。

### 2.2 选型粒度洞察（✅ 立字据）

市面引擎（backtrader/nautilus）是"策略研究/实盘"**平台**；我们需要的只是"信号→成交→账→统计"**账务内核**（呈现与 AI 叙事自研是产品本体）。**选型粒度=内核不是平台**——四个候选"不合身"的根源。

### 2.3 小一案：分层借（🔧 2026-09-18 业界实证后修正，见 2.5）

- **撮合/资金账**（信号→成交→现金/持仓/费用/滑点）：**自研薄层**——"信号级+市价+≤5 万根"范围内是几百行连接件，不是轮子；
- **统计口径**（Sharpe 年化/回撤/盈亏比/胜率）：原案"必须借库"，实证后放宽为**可自研但必须 golden test 对照成熟实现**（借 empyrical/ffn 降为可选加分项）；
- **正确性**：golden test 制度化——Vibe-Trading `evals/` 评测套件思想直接学（已知答案案例集）。
- 总原则：**不发明口径、不发明账务模型，只写最薄连接层**；对照测试是安全网。
- **🔑 实证翻案（2.5）**：两家同行 MIT/Apache 许可干净 → **可直接移植同行开源引擎**（借 Vibe-Trading 的 backtest 包改造适配，保留 NOTICE 即合规）——"尽量不自研"的正解=抄同行作业，不抄通用框架。

### 2.4 路线分叉（🔴 前置开关，决定 2.3 是否成立）

**AgentKline 的 Apache-2.0 承诺可否松动？**
- 松（接受运行时 GPL 依赖不打包）→ backtrader 仍是账务最稳选项；
- 死守 Apache 纯度 → 走 2.3 分层借路线。

### 2.5 业界实证：两家同行 git 仓库深挖（✅ 2026-09-18 用户指令调研）

**总答案：两家全自研，同一"Pandas/NumPy 薄账务层"流派，零回测框架依赖。**

| | Vibe-Trading（HKUDS，34.2k★） | QuantDinger（OpenByteInc，12.2k★） |
|---|---|---|
| 引擎 | 自研 `agent/backtest/` 包 | 自研 `app/services/backtest_engine/` |
| 许可 | **MIT** ✅ 与我们兼容 | **Apache-2.0**（后端）✅ 与我们兼容 |
| 契约 | `signal_engine.py` **产信号**，引擎吃信号算账 | Strategy API V2 **产意图**（order_target_percent），引擎撮合 |
| 时序 | 防未来函数（config 声明式） | **"收盘确认、次开盘成交"**（无未来函数行业标准，明文） |
| 成本 | config 声明 commission/slippage | commission 每笔+slippage 默认 0.0005；资金费诚实标注 `fundingMode=not_modeled` |
| 基准 | — | `set_benchmark` + excess return 一等公民 |
| 结果 | trades/equity/metrics | `resultStatus` 三级（no_signals/open_position_only/completed_trades）+ executions/closedTrades/orderLedger/holdingSnapshots/equityCurve/drawdown/win rate/PF/benchmark/excess/dataProvenance/executionAssumptions |
| 进阶 | evals 评测套件（已知答案案例集） | Strategy evolution：TPE/网格/随机+walk-forward+盲测+PBO/Deflated Sharpe/MC（=规划池"参数扫描"，人家已实现可参考） |

**关键推论（按重要度）：**
1. **🔑 借代码路线成立**：MIT/Apache 均可合规移植（保 NOTICE）——"尽量不自研"正解=**移植/改造同行引擎**，而非 backtrader（GPL 堵死）。
2. **🔑 契约修正案（挂账收口对账）**：业界契约=**策略产信号/意图，引擎算账**；v0.4 施工单 §3 的 `main→{trades,equity}` 脚本全算形状应修正——脚本只做判断，账务口径统一在引擎（AI 生成更稳、统计唯一）。顺带 QuantDinger"图表指标不得下单、须转策略才可回测"=咱 R1 kind 二分同构再印证。
3. **抄作业清单**：结果字段裁剪 / "收盘确认次开盘成交"时序 / 基准一等公民 / 成本配置化进 run form（dates/初始资金/成本/杠杆/参数——与 run_backtest(strategy,params,target) 对齐）/ 诚实标注 executionAssumptions / evals 评测套件制度化。
4. **不抄**：QuantDinger 多标的组合（universe/portfolio）——咱一标的一板只取其 CTA 单标的形态；`Crypto:BTC/USDT@okx:swap` 统一命名空间也不学（咱 7.1 定了二元组，各适配各的场景）。
5. 保护规则（止损挂 entry、gap 触发按 bar open、保守优先级）——本期边界无高级委托，记为后续参考。

### 2.6 源码深挖报告（✅ 2026-09-18，用户指令：扒实现、讲原理、点坑点）

**通俗架构（两共同范式）**：备料(loader)→备考(产信号)→监考安检(AST沙箱)→阅卷记账(引擎撮合)→成绩单(metrics)。核心思想：**考生只许答题不许改分数**——策略只产信号/意图，算账全在引擎。

**Vibe-Trading 运行原理（源码实锤）**：runner.py 读 config.json（Pydantic 严校验：日期序/initial_cash>0/interval 白名单）→ 选 loader 得 data_map → 两层 AST 安检 → `SignalEngine().generate(data_map)→{symbol:信号Series}`（无参实例化纯函数，与我们 main(params,ohlcv) 同构）→ engines/base.py 逐 bar 撮合（base=100KB 账务主干+各市场规则适配）→ metrics.py 成绩单。账本四件套（frozen dataclass）：Position / FillRecord（**fill 是证据非账户状态第二来源**）/ TradeRecord（回合；exit_reason=signal|liquidation|**end_of_backtest 强平语义**）/ EquitySnapshot（**equity=capital+margin_in_use+unrealized 恒等式**）。

**坑点分级清单**：
- 🔴 金融红线 8 条：①未来函数（warmup_bars/evaluation_start_date 排除预热段污染+QuantDinger"收盘确认次开盘成交"时序+pit 基本面）②收益率口径（买入持有=P尾/P头-1 **禁止复利乘积**，#872 实锤 +39560% vs 真实 -42.7%）③年化因子按市场日历（股票 252/crypto 365/外汇 260+日内 bars_per_day 按源，事故注释"误用默认 1 全错年化"）④回撤 HWM 锚=initial_cash（非首根 bar）⑤pnl_pct 分母=entry_margin+费用双轨（fill.fee 逐笔 vs TradeRecord.commission=进出合计）⑥加减仓 compressed-position 记账（部分减仓按比例摊成本/持有期，最易错）⑦end_of_backtest 强平语义⑧**研究/交易隔离墙：策略代码绝对不可触达 place_order**（VT-001 红线，src.trading 前缀 import 全封）。
- 🟠 工程陷阱 4 条：AST 沙箱 MEASURED RESIDUAL 诚实清单（inspect/operator/threading/tempfile 仍可达）+对象图穿越（__mro__/__subclasses__）与 getattr 变形绕过封堵=审计结晶自写必踩坑；sign-safe returns（pct_change 假设价>0，#872 负价防御）；小样本守卫（单 bar std ddof=1=NaN 毒化 Sharpe/溢出守卫）；gap 归因双口径（统计 vs 相关性不能混）。
- 🟡 巧思：1M 月 vs 1m 分钟大小写坑（#1479）、config 拒绝非正 initial_cash、基准全家桶（excess/IR/TE/beta）、换手双口径。

**判断结论（推荐 B，待拍板⓪b）**：
- A 整包移植 ❌（base.py 2500 行里 90% 是 A股 T+1/印度/越南/韩国/期权等用不上的市场规则，维护债重）
- **B 裁剪移植 ✅**：models.py 原样搬 + metrics.py 公式搬 + **AST 沙箱全套搬** + base.py 只搬单标的账务主干；多市场文件砍掉
- C 纯自研 🔶（账务可自写但沙箱不自造）
- **B 为骨 + golden test 为网**：用其引擎跑基准策略生成标准答案逐数对照；QuantDinger 语义（结果字段/时序）照抄进契约。理由：契约天然亲和（单标的是多标的退化情形）；沙箱=AI 生成代码刚需且威胁模型同构（VT-001）；MIT 合规仅需保留 NOTICE。
- **⚠️ 移植义务**：MIT 保留原版权 NOTICE——入收口清单，正式文档注明代码出处。

### 2.7 架构重定位：引擎=插件（✅ 用户洞察 2026-09-18，0.6 骨架定型）

**四层插件图景**：数据层（datasource 插件→board ohlcv，✅已有）/ 策略层（kind=strategy→信号意图，✅占位）/ **引擎层（backtest engine 插件→规范化结果，0.6 新增）** / 呈现层（结果实例→可视化四件套+AI 归因，产品差异点）。引擎只是第三根插件柱，四层解耦各自可换；引擎直接吃现场 ohlcv（数据层白捡）。

**五引擎黑箱对照（实证）**：输入三件套全中（OHLCV/策略逻辑/运行参数=窗口+资金+成本[+杠杆/基准]）；输出三件套全中（equity 曲线/trades 记录/stats 统计[+过程数据]）；唯一真分歧=策略形态（纯信号 vs 回调意图）。

**策略范式调和（接口定型）**：
- 纯信号=预先声明目标仓位表，引擎照表记账（研究语言：快/确定性/防未来函数/AI 生成友好）；回调意图=引擎逐 bar 调 next()，策略见账户状态（持仓/现金/挂单）发下单请求，单子有生命周期（提交→排队→成交/拒绝/撤单）（交易语言：条件单/分批看现金/盯成交）。
- 调和方向不对称：信号→回调引擎=查表 shim ~50 行（backtrader 有 SignalStrategy 基类）容易；回调→信号引擎=**不可能**（账户依赖循环依赖，非纯函数提取不出信号表）。
- **定型三条**：①输出侧统一=结果 schema 硬契约（范式无关，画板只吃结果）②输入侧钦定**纯信号+目标仓位语义**（状态无关化解账户依赖；与 indicator 的 main(params,ohlcv) 同构白捡契约；90% 研究场景覆盖）③**逃生舱**=高级策略允许引擎原生格式跑（插件私有模式，结果照样归一化，代价=不可跨引擎移植）。
- 适配盘点：vectorbt（from_signals 天生）/Vibe（generate()≈1:1）**最易**；backtrader/backtesting.py（shim 50 行+输出映射）**好做**；**QuantDinger 是平台不是库**（PostgreSQL+workers）嵌不进，只当语义参考。工作量真身=**输出归一化+口径合规**（golden test 准生证），输入 shim 是体力活。
- 🕳️ 埋雷：订单生命周期=真分歧（限价/止损/撤单只有回调派有）。0.6 市价信号级无感；规划池做高级委托时信号契约扩"订单事件"（时间/类型/价格/挂单关联），届时适配难度分化（backtrader 全支持/矢量派限价在 PRO）。

**接口三契约（草案）**：①结果契约（硬）`{equity[], trades[], stats{}, holdings?/orders?, executionAssumptions}`——坑点清单全部升格为口径合规要求（#872 价格相对/年化日历/回撤锚 initial_cash/pnl_pct 分母/end_of_backtest 强平），golden test 验收；②调用范式 `run_backtest(engine, board_ohlcv, strategy, params)→result_id`；③策略契约=kind=strategy 的 main 定稿（见 §4）。

**连锁红利**：⓪b 选型烟消云散——内置引擎=默认插件实现细节（自研薄层/移植 Vibe/包壳 backtrader 均可，GPL 隔离在插件边界外）；风险被接口隔离（引擎错了换插件，非产品事故）；开发重心归位接口/呈现/归因叙事。

### 2.8 策略范式二分定案（✅ 2026-09-18 用户提案，小一赞成并认账 2.7 之"统一优先"劣于二分）

**定型**：策略分两式，引擎声明支持哪种，**输出统一进结果 schema**。
- **signal 式**（向量化引擎）：`main(params, ohlcv) → 目标仓位表`——纯函数，快速研究/初步验证（粗筛）；
- **event 式**（事件驱动引擎）：`initialize(ctx)` + `on_bar(ctx, bar)`——看账户状态（持仓/现金/挂单）发意图，**高保真模拟实盘**（精算）。
- 映射真实工作流：粗筛（向量化秒级快跑筛掉坏想法）→ 精算（幸存者上事件驱动确认）。

**落地机制（与既有体系同构）**：
- `kind=strategy` 不变，脚本顶层声明 `STRATEGY_MODE = "signal" | "event"`（ast 静态抽取，与 CAPS/IDENTITY 同族；与 datasource 的 poll/once 运行模式类比）；
- 引擎插件 CAPS 声明 `{"signal": bool, "event": bool}`——只声明能力不解释内部，黑箱不破；
- run_backtest 匹配校验 strategy.STRATEGY_MODE × engine.CAPS，不匹配清晰报错引导（CAPS_MISMATCH 同族）；
- **最小事件契约我们自定**（initialize/on_bar），各引擎插件翻译成自家 Strategy 类——是引擎适配我们，backtrader 类继承风格不侵入脚本层。

**小一补三拼图（用户入笔记即认）**：
1. **输出仍统一**（命根子）：不统一的是输入（策略写法），统一的是输出——`{equity, trades, stats, ...}` 结果 schema 硬契约，画板可视化四件套与归因 walk-through 范式无关；
2. 匹配校验机制（上表）；
3. **红利：粗筛↔精算对账**——同策略先 signal 快跑再 event 精算，两次结果同画板对照（差异高亮）= 研究工作流产品化 + 天然 golden test（互为验证），引擎正确性审计白送。

**措辞钉准**：事件驱动=「高保真模拟」非「生产级回测」（仍是模拟：成交假设/滑点/资金费皆近似），`executionAssumptions` 诚实声明两种模式皆不可省——将来进文档与统计卡。

**替代 2.7 的输入侧定型条**：2.7「钦定纯信号+逃生舱」作废（❌ 禁复活），以本节二分方案为准；2.7 输出侧统一与其余内容照旧有效。

### 2.9 范例插件选型与许可隔离定案（✅ 2026-09-18 用户拍板）

**范例定案（两个，各一独立 git 仓库，不选多）**：

| 范例 | 范式 | 许可 | 使命 |
|------|------|------|------|
| **Vibe-Trading backtest** | 向量化（signal） | MIT | 验证 signal 契约+结果归一化；白捡 AST 沙箱与 metrics 口径材料 |
| **backtrader** | 事件驱动（event） | GPL-3.0 | 验证 event 契约（订单类型最全=压力测试）；试金石与范例二合一 |

- **稳定后再扩展**其他插件（vectorbt 等留社区位）；
- **自研薄核 eventlite 搁置**（❌ 非否决：仓库隔离后 backtrader 直接上岗，薄核非必需；将来要"零依赖参考实现"再启）；
- backtrader 独立包**同进程 import 可**（分发隔离已合规），子进程隔离降级为可选加固。

**许可隔离方案（用户提案独立仓库+可选安装，✅ 合规=业界标准姿势）**：
- 合规链条：copyleft 仅在**分发衍生作品**时触发——主包只分发接口零引擎代码（无义务）；GPL 插件仓库以 GPL 分发自担义务；用户自组合=自用不触发。每环无违规分发（Linux multiverse/VS Code 插件/QGIS 先例）。
- 三保险带：①**永不组合分发**（商业化也不打全家桶——只分发插座，不分发电器）②接口留进程隔离选项（同进程/子进程 RPC 两用，默认同进程）③文档明示各插件许可（"本插件 GPL-3.0，与 Apache 主包独立许可，用户自担组合责任"）。
- 两坑：**AGPL 网络条款**（web 画板形态下 backtesting.py 被弃选的决定性理由）；vectorbt Commons Clause 禁售卖（社区位标注）。

**工程骨架**：
```
git: agentkline            （Apache-2.0 主包）：engine 插件接口 ABC + entry_points 发现（零引擎依赖）
git: agentkline-engine-vibe       （MIT，向量化范例插件包）
git: agentkline-engine-backtrader （GPL-3.0，事件范例插件包）
```
主包启动发现已装插件、加载处打许可提示——**发现≠分发**。

**范例用法=双向翻译演习**（倒逼契约定稿）：①signal 契约→Vibe 跑通（卡壳=信号契约缺口）②event 契约→backtrader shim 跑通（装不下的能力=契约边界入规划池）③两边结果归一化到结果 schema（卡壳=结果契约缺口）。演习打完契约才算定稿。

## 3. 回测引擎边界（✅ 定稿 2026-09-18，三清单版，职责澄清后落账）

**总原则**：引擎是"模拟交易账"的账务计算器——能力向"研究可信"看齐非"交易完备"；缺的机制必须偏保守+executionAssumptions 亮牌，绝不装有。**引擎出秤，我们出铭牌、检定证和读数规范**（caps 声明/golden test 口径审计/结果 schema）——适配层只翻译输入归一化输出，**不碰秤砣**（成交/账务/单位=引擎撮合私事）。

### 清单 A：我们产品与契约的边界（拍定）
- 单标的（board 现场 ohlcv 一次 run）、单周期（tf 槽数据）；
- 策略契约表达面：signal 式（目标仓位表+**entry 级保护参数** stop_loss_pct/take_profit_pct——持仓附带规则非订单类型，保守触发：止损>止盈，bar 内触价按触发价）；event 式（initialize/on_bar 最小 context）；
- **杠杆跟随引擎能力**（caps `leverage: bool`）支持即开放——唯亮牌义务（executionAssumptions+统计卡"含杠杆"标注），不禁止不限制；
- 只产回测结果，不碰纸面/实盘（铁律）；数据护栏继承 max_bars=50000；同步运行+超时上限+串行锁；
- ②基准对照**并入结果契约**（benchmark_return/excess_return 本属 stats 字段，五引擎标配）。

### 清单 B：范例引擎原样声明（照单亮牌）
Vibe/backtrader 各自撮合能力照原样（backtrader 限价/止损单能力=**逃生舱面**非标准面）；entry 保护由插件映射自家机制；lot 取整=引擎私事，executionAssumptions 转述。

### 清单 C：进规划池（见 §9 规划池总账）；④持久化、⑤回撤 region=**挂起排队**（活钉子，非池）。







## 4. strategy 契约转正（✅ 定稿 2026-09-18，五家调研+形态之争+参数分层收束）

**形态定案：函数式 + 可选钩子函数族 + ctx.state**（否决类继承——真类继承仅 backtrader/backtesting.py 两家框架文化产物，QD 功能最全却用模块函数+g 验证了函数式路线；类解决的状态/扩展两问题由 **ctx.state 运行隔离容器**+**钩子族**承接；函数式对 AI 生成/ast 校验/安全沙箱全面友好）。

**演进三承诺（写进契约文本）**：钩子只增不改（新钩子皆可选，老策略永远能跑）｜ctx 面只增不删｜返回结构只增列不改列——**扩展性靠演进规则，不靠继承树**。

**signal 式**（向量化/粗筛）：
```python
STRATEGY_MODE = "signal"; NAME = "双均线快筛"; WARMUP = 50
PROTECTION = {"stop_loss_pct": 0.05, "take_profit_pct": 0.1}   # 契约级，引擎消费
PARAMS = {"fast": 10, "slow": 50}                              # 策略私有，脚本消费

def main(params, ohlcv):
    ...
    return {"target": [...], "reason": [...]}   # 目标仓位权重表；reason=归因原材料
```

**event 式**（事件驱动/精算）：
```python
STRATEGY_MODE = "event"
def initialize(ctx):
    ctx.state["x"] = 0        # 🆕 跨bar记忆的家（run 隔离），模块级变量禁用
def on_bar(ctx, bar):
    ctx.target(1.0, reason="ma_cross_up")   # 唯一写出口（目标仓位语义，两式对账根基）
    # ctx.close(reason=...) 便捷平仓
# ctx 最小面：只读 data(渐进ohlcv防未来函数)/position/cash/equity/params/now；写出 target/close
# 未来扩展例：def on_order_filled(ctx, event) —— 随订单事件开闸新增，老策略无感
```

**声明六件套（ast 静态抽取家族）**：`STRATEGY_MODE`（signal|event）｜`NAME`/`DESC`｜`WARMUP`（预热段排除绩效，#872 契约化）｜`PROTECTION`（契约级保护，**键名白名单**一期 stop_loss_pct/take_profit_pct——交易域参数非策略参数，引擎映射自家保护机制）｜`PARAMS`（策略私有）｜覆盖语义=声明默认+run 时覆盖（0.4 PARAMS 同款）。
**校验**：save_script 保存即验——MODE_MISMATCH（signal 必有 main/event 必有 on_bar）+PROTECTION 白名单+声明族字面合法性。
**design notes**：event 写出口不给 buy/sell 订单 API（订单生命周期随"订单事件扩展"入池开闸）；per-entry 保护覆盖列=扩展留口；ctx 给类型定义（Protocol）供 IDE。
**连锁**：v0.4 施工单 §3 旧契约 `main→{trades,equity}` **作废**（脚本全算形状入禁复活），以此为准对账；脚本编写指南/skill 0.6 补 strategy 双式章节。

## 5. 回测实例模型（✅ ③ 定稿 2026-09-18：abcd 全过 + 可手动删除）

**核心语义（a）：结果实例=一次运行的冻结实验记录（实验日志），不是可重算的配方。** 血统=blob 族（与指标 blob/markers 同族，跟现场共存亡不归档）；**重跑=新建实例不覆盖**——实验记录不可改写（科研底线，也是"第 3 版 vs 第 1 版"归因对照的基础）。

**字段全景（BacktestResult）**：
- 身份（b）：`result_id` 自动生成（macd_2 式同族）+ `display_name` 可改（"双均线快筛 v1"）；
- 引擎指纹：engine 插件 id+版本+扩展参数快照；策略指纹：strategy 脚本 id+STRATEGY_MODE+params 快照；
- 运行快照：标准区参数（窗口/资金/费用/滑点/杠杆/基准）+ executionAssumptions 亮牌；
- **数据指纹（c）**：board/tf/数据窗口（bar 数/首尾时间）——锚定"跑的是哪份数据"；数据变更后旧结果**标注基于旧快照**不自动失效（冻结原则）；
- 产物：equity[]/trades[]/stats{}/过程数据。

**多挂对照=粗筛精算对账的载体**：一板 N 结果并存，可视化层对照（equity 叠加副图+stats 对比表+差异高亮）。
**性能（d，沿 v0.4 §10 教训）**：get_result **摘要先行**（stats+元信息），equity/trades 大数组窗口分页，不整包推。
**归因联动**：trades→markers 是**派生物**（归因 skill 调 set_markers 打标），不入结果存储，保持结果纯净。
**删除语义（用户补充条款）**：结果记录**可手动删除**（UI 删除入口+二次确认防手滑 + MCP delete_result）——**冻结=不可改写（重跑不覆盖），不等于不可清理**；"实验记录本可撕页、不可涂改"：删除是清理权，覆盖是篡改权，两码事。
**与指标实例同构对照**：inst_id↔result_id；recipe 重算↔结果**冻结不重算**；blob 物化↔产物本体。

## 6. 可视化呈现（✅ 定稿 2026-09-18：对标调研+六件套+差异五刀+前端实践）

**总原则：结果长在 K 线上，不长在报表里**——结果作为图层叠加在"现场"上（equity 与 K 线同轴联动/交易点打在 bar 上/统计卡浮角落），AI 归因叙事的物质基础（set_view_range 推到亏损单现场重演）。市面两派（图派 TV/backtesting.py/vectorbt vs 报告派聚宽/QD）皆无此形态。

**六件套**（原四件+对标补两件）：
1. equity 副图（0.4 subplot 体系；单结果绝对值/多结果归一 100 叠加+基准虚线+同轴联动）；
2. 交易 marker（set_markers 复用；**选中结果打点**图层心智/reason 文本点开看原因/亏损单红显）；
3. 统计卡（右上浮层；单结果核心指标+executionAssumptions 亮牌入口+含杠杆警示；多结果对比表差异高亮=对账读数面）；
4. 对照视图（结果切换器挂身份证卡；trades 级差异后置）；
5. **持仓区间带**（对标抄 backtesting.py tractor beams 精华：持仓段半透明背景，点+段互补）；
6. **交易明细面板**（trades 表格，点击行跳图上 marker 表图联动）。

**差异五刀（立字据）**：①现场+图层+AI 运镜叙事（全市场零）②reason 语义通道③多结果同场对照④三族资产同场（结果 marker+划线+标记，AI 补刀标注）⑤executionAssumptions 亮牌。月度收益热力图=报表思维产物**入池**。

**⑤ 拆解定案**：a 回撤高亮=equity 子图**内置渲染**（underwater 水下图，行业标准画法，零成本，不动画线系统）；b **region 矩形型重新立项**="AI 叙事区间标注笔"（框亏损区间/盘整段/事件窗口/训练验证分段；画线第四种笔"面"；**API 笔先例**——画图池的鼠标交互大头不动仍留池）；c region 排期 0.6.x（0.6.0 归因用 marker+hline 够讲）。

**前端开发实践（工程义务）**：**组件画廊常驻 dev 壳 + feature flag 直集成**——六件套独立组件模块（props 进数据出零全局依赖=前端插件哲学同构）；dev_gallery.html 用 mock 数据常驻渲染（AI 可浏览器 skill 自我验证，秒刷新反复调）；主页面 import 同组件+flag（?beta/设置开关）控制暴露——**零搬家零污染**，画廊与主页面双处验证防水土不服；稳定后 flag 默认开、画廊保留常驻调试工具。否决：临时子页面调好并入（搬家走样）/纯主页面直改（半成品污染）。

## 7. 归因 walkthrough skill（✅ 大方向共识，核心差异点）

读结果实例 → 亏损单自动打标 → set_view_range 逐单运镜 → AI 边走边讲（图上画线辅助）。新增独立 skill 或扩写 ai-walkthrough，实现时定。

## 8. 回测面板（✅ UI 双区制定案 2026-09-18）

现场身份证卡加"跑回测"入口 → **通用回测面板双区制**（否决每引擎定制 UI[前端组件注入协议成本高]与纯通用[阉割引擎特性]）：
- **标准区（我们定运行参数契约，保可比性）**：回测窗口/初始资金/费用/滑点/杠杆（引擎不支持则灰显）/基准 + 策略参数（复用 0.4 PARAMS→动态表单）；语义全局一致=粗筛精算对账与跨引擎对照的前提；插件把标准参数译成自家配置名（cash/commission 等，与输入 shim 同层）；
- **引擎扩展区（插件声明 CONFIG_SCHEMA 动态渲染）**：声明式 dict/JSON Schema→前端通用表单渲染器画出，值原样透传插件自译；backtrader 露 sizer/cheat、Vibe 露校准参数各自声明，我们零开发；
- 同构红利：PARAMS 与 CONFIG_SCHEMA 共用一套动态表单渲染器；run_backtest=标准参数+扩展 dict，AI 只背一份通用语义。
- 结果列表/对照视图细节随 §5 拍板后细化。

## 9. 版本排布（✅ 定稿 2026-09-18 六版小步，用户裁决：粒度=一版一步可验证，事件压轴）

| 版本 | 名 | 内容 | 工程量 | 验收 |
|------|----|------|--------|------|
| **0.6.0** | 向量内核 | signal 契约落地（六件套+MODE_MISMATCH）+结果实例模型+run_backtest 等接口最小面+**builtin 向量引擎**（撮合核 signal 路径：市价/收盘确认次开盘/费用滑点/entry 保护/口径合规）+双区面板最简+最简呈现两件（equity 子图+统计卡） | 中大 | signal 策略跑通出结果 |
| **0.6.1** | 原版对齐 | `engine-vibe` 插件包（独立仓库）+golden test 体系（evals 案例集，builtin↔Vibe 逐数对照） | 中 | **"结果和原版一样"** |
| **0.6.2** | 现场呈现 | 六件套补全+差异五刀+组件画廊 dev 壳+归因 walk-through skill | 中 | 对标共识不缺、差异可见 |
| **0.6.3** | 持久化 | **④ 号钉捞回**：JSON 名册+结果实例产物落盘+启动恢复 | 小 | 重启不丢 |
| **0.6.4** | 事件内核 | event 契约落地（initialize/on_bar/ctx.state/钩子族）+builtin 事件驱动器（共用撮合核+ctx）+**两式互验**（同逻辑 signal vs event 对账） | 中大 | event 跑通、两式对账 |
| **0.6.5** | 三引擎对齐 | `engine-backtrader` 插件包（事件 shim/订单映射/归一化）+golden test 扩展 | 中 | 三引擎结果一致 |

**排布原则**：一版一步可验证（AI 写码会话一次承接一版）；**事件压轴**（event 式的 ctx 运行时/钩子调度/两式对账需撮合核、契约、结果模型全稳才做得好——排最后是等地基长齐）；**每版闭环**（0.6.0 跑了能看→0.6.1 结果可信→0.6.2 看得爽→0.6.3 关机不丢→0.6.4/55 事件收官，无半截版本）；版本号=步骤非大小，六小版全进 0.6 带（向后兼容增量），攒批发版老规矩。范例双仓独立发版解耦：Vibe 随 0.6.1、backtrader 随 0.6.5。builtin 引擎走插件接口实现=参考实现自证+golden test 内部基准（eventlite 搁置件转正，builtin/custom 双根同构）。

### 规划池总账（✅ 2026-09-18 落账，"该进池的进池"）

| 域 | 内容 | 状态 |
|----|------|------|
| **A 引擎能力扩展** | 多标的组合回测（universe/portfolio，QD 参考）／多周期联合策略／高级委托全家桶（限价/止损单/追踪/OCO/条件单/撤单+订单事件扩展[2.8 埋雷]，backtrader 参照）／杠杆保证金强平**自建建模**+资金费 funding（引擎自带杠杆=一期开放亮牌，池里是自建）／订单簿 tick 级/成交量约束／lot 精确建模（随市场插件）／参数扫描 walk-forward（QD Strategy evolution 全家桶参考） | 真池 |
| **B 产品能力** | 持久化（⚠️④挂起排队）／登录体系（web 写端点收权）／L2 subprocess 沙箱／画图鼠标交互（⚠️⑤回撤 region 挂起排队）／board 管理残余 | 真池 |
| **C 搁置件** | 纸面交易/实盘执行（0.6 铁律不碰，另开规划轮）／事件驱动自研薄核 eventlite（想要零依赖参考实现再启）／更多引擎插件（vectorbt 等社区位，两范例稳定后） | 搁置 |

---

## 待拍板清单（本轮）

- [x] ⓪ ~~许可证承诺松紧~~ → **✅ 被 2.5 实证降权**：backtrader 路线弃（GPL），借同行 MIT/Apache 引擎与自研薄层均不触许可问题，此钉拆除
- [x] ⓪b ~~引擎路线终选~~ → **✅ 三步走完**：2.7 消解选型（引擎=插件）→ 2.9 范例定案（Vibe-MIT 向量化 + backtrader-GPL 事件驱动，各一 git 仓库）+许可隔离方案（独立仓库+可选安装，合规）；默认插件随范例走，稳定后扩展社区插件
- [x] ⓪c ~~策略契约定稿~~ → **✅ 2026-09-18 §2.8 二分定案**：signal/event 两式+STRATEGY_MODE 声明+引擎 CAPS 匹配校验+输出统一结果 schema（2.7"钦定纯信号+逃生舱"作废留痕）；连锁修正 v0.4 施工单 §3，收口对账
- [x] ⓪d ~~接口三契约过目~~ → **✅ 随 §2.8 认定**：结果契约=硬规范（含口径合规）/run_backtest 调用范式/策略契约二式——三契约骨架成立，字段级细化随 §4/§5 走
- [x] ① 引擎边界 → **✅ 2026-09-18 §3 三清单版定稿**：产品契约边界/范例声明面/规划池；杠杆跟随引擎能力亮牌制、entry 保护进 signal 契约、lot 转述；UI 双区制落 §8
- [x] ② 基准对照 → **✅ 并入结果契约**（benchmark_return/excess_return 本属 stats 字段，五引擎标配，不占独立钉）
- [x] ③ 结果实例多挂 + result_id → **✅ 2026-09-18 §5 定稿**：冻结实验记录语义（重跑=新实例不覆盖）+abcd 全过+**可手动删除**（撕页可、涂改不可）
- [x] ④ 持久化并入 0.6.0 → **⏸️ 挂起排队**（用户裁定后续聊，非死池）
- [x] ⑤ 回撤高亮 → **✅ 2026-09-18 §6 拆解定案**：a 回撤=equity 子图 underwater 内置渲染（零成本）b region=AI 叙事标注笔立项（API 笔先例）c 排期 0.6.x
- [x] §6 可视化呈现 → **✅ 定稿**：六件套+差异五刀+前端开发实践（组件画廊+flag）
- [x] **✅ 0.6 全盘收官（2026-09-18）**：§1–§9 九节全绿，待拍板全清——§9 六版排布定稿（0.6.0 向量内核→0.6.1 原版对齐→0.6.2 现场呈现→0.6.3 持久化→0.6.4 事件内核→0.6.5 三引擎对齐）。下一步=重梳正式《0.6 需求与改动点》文档（收口清单）。

## 收口清单（讨论结束后做）

- [x] ~~重梳为正式《0.6 需求与改动点》文档~~ → **✅ 2026-10-01 已产出 `docs/process/v0.6-需求与改动点.md`**（十四节：六版排布/哲学与 v0.4 对账/R1-R9 需求/改动清单/DoD/否决清单/规划池/开放项）。冲突时以正式文档为准，本笔记退位为决议依据与演化留痕档案。
- [ ] 盘点接口改动面（run_backtest/get_results 等新工具与 REST、result_id 换义面）
- [ ] 与 0.4 施工单 §12 开放项对账销账
- [ ] 文档连锁（strategy 编写指南/归因 skill/API 文档）
- [ ] 引擎验收标准（DoD：性能基准/回测正确性对照案例）
