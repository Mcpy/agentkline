# AgentKline v0.4 架构讨论笔记

> 性质：**十节全部收口 ✅**（09-18 完成全文档体检，见 §9），待办只剩版本切分一笔账 + 重梳为正式《v0.4 需求与改动点》文档。画图扩展与回测=已预告的未来议题（不影响本模型层）。
> 参与：老大 + 小一。起始：2026-09-18。基线版本：v0.3.2（fb41680）。

---

## 〇、迭代缘起（交互层，⚠️ 部分决议已被 §6 一标的一板推翻）

由"用户自助选标的 + 右侧自选栏"需求触发，升级为一次**架构层级重构**。交互层的共识（2026-09-17/18 两轮讨论，用户整体认可建议）：

- ~~symbol 升为 board 一等公民；选标的作用于整个 board 所有周期~~ → **§6 终态**：board 只绑一个标的且不可变，"作用于整板"由模型天然成立。
- 自选表做成**全局**（不绑 board）；quotes 轮询 3~5s、标的多时限流、面板折叠时暂停轮询。
- ~~点自选表行：单击=换当前 board 标的~~ → **§6 改向**：点行=跳转到该 symbol 已有 board（无则新建）；交互细节重议。
- ~~AI 已画的标记/划线：切标的时按 (board, symbol) 归档，切回自动恢复~~ → ❌ **§6 作废**：无换标的场景 ⇒ 无坐标系摧毁场景 ⇒ 归档机制整块蒸发。
- 人与 AI 并发改视图：不做锁，last-write-wins + 日志面板提示。多用户隔离留给 v0.5。
- 分期维持：P1 symbol 搜索+选择 → P2 右侧自选栏+quotes → P3 分组/持久化。

---

## 一、脚本分类（✅ 2026-09-18 已达成一致）

**原提案**（用户）：脚本分 3 类——在线 K 线数据 / 离线 K 线数据 / 指标。

**结论：拆成两层，不能混维度。**

### 层一：脚本类型 kind（由 I/O 契约硬决定）

| kind | 契约 | 备注 |
|------|------|------|
| `datasource` | `main(params) → bars[]` | 能力用可选方法声明：`until`（回溯）、`list_symbols(query)`、`ticker(params)` |
| `indicator` | `main(params, ohlcv) → values/lines/markers` | 纯函数 |
| `strategy`（预留名分，可暂不实现） | `main(params, ohlcv) → trades/equity/markers` | 回测产物非 K 线非指标，晚拆不如早立 |

### 层二：数据槽位的来源模式（内部概念词：binding）

> ⚠️ 2026-09-18 修订（§4"一切皆脚本"）：原三模式含 push，现收敛为两模式；binding 一词退役为文档概念词，接口面用 `kline_source` 三件套。

1. **poll**：datasource 脚本 + params，服务端按间隔轮询（= 原"在线"）
2. **once**：脚本跑一次物化，不订阅（= 原"离线·脚本"；含"固定数据脚本"与 CSV 解析脚本）
3. ~~**push**：API 直灌原始数据~~ ❌ **已废除**——K 线真相层必须可溯源到脚本配方，原始数据通道永久出局（见 §4）。

关键论据：`poll_interval>0/=0` 已证明在线/离线是**同一脚本的运行模式**，不是脚本类别（ccxt 实时=在线、回测拉历史=离线；mock 小改即可变在线）。

### 已确认的三个点

1. ✅ 两层拆分：kind 管契约、运行模式进槽位配置不进 kind。
2. ✅ `strategy` 现在立名分（可先不实现）。
3. ✅ 槽位配置抽象统一覆盖 K 线和指标两类数据对象。~~（原表述：指标同样有脚本/推送双生产者——人和 AI 在通道上平权）~~ **修订表述**：K 线槽位**仅脚本单生产者**（真相层严格）；指标槽位保留 **recipe/直喂双生产者**（结论层自由）。"平权"的新含义=人与 AI 都只能通过脚本给 K 线，通道上人人平等、无旁路。

### 排除项（明确不做的，含后被推翻的）

- ~~CSV/推送不是脚本类，是 push 绑定~~ → **终态**：raw push 通道永久出局；**CSV 脚本化**为内置 `datasource/csv`（params.path）。
- 合成标的（价差/组合）不需要新 kind——datasource 脚本内部自己合成输出 bars。
- 不开"画线/标记脚本"——标记走 API 写入，不给沙箱找事。

---

## 二、脚本存储结构（✅ 2026-09-18 已达成一致）

现状：`scripts/` 单层平铺 8 个脚本，指标和数据源混在一起。

**决议（四点，用户全票，其中第 4 点用户改选硬切）：**

1. **目录即 kind**：`datasource/ indicator/ strategy/`（strategy 空占位）。契约由所在目录推断+加载校验，不在文件内声明 KIND（避免双真相源）。
2. **双根**：
   - builtin：`agentkline/resources/scripts/`，随 pip 包发布，**运行时对人和 AI 均只读**（安全边界）；
   - custom：现有 `scripts_dir` 配置（默认项目 `scripts/`），可写，**AI 写的脚本一律落 custom**。
3. **允许同名 shadow**：查找顺序 custom→builtin；`list_scripts` 返回带 `source: builtin|custom`，执行日志回报实际加载路径（防"改了没生效"冤案）。
4. **path 新格式 `kind/name`，硬切**：裸文件名旧引用直接 400，**不留兼容层、不迁就旧配置**（v0.4 定性为破坏性版本）。

预留演化：脚本包形态（name 即子目录含 main.py，策略脚本带辅助模块）——现在不做，目录结构装得下。

---

## 三、脚本元数据与命名（✅ 2026-09-18 已达成一致）

问题（用户提出）：API 调用/用户选择用的"名字"是脚本文件名，还是脚本里内置的 name/describe 字段？若内置，引擎是否要多一次"加载"才能拿到信息？

**决议（2026-09-18 全部拍板）：**

1. ✅ **id = kind/文件名stem**、唯一技术标识，API/状态/WS/绑定/日志只认 id；文件名 stem 字符校验 `[a-z0-9_]+`（小写）；内部不设可引用的 name；`NAME` 语义降级为纯显示名；`label(params)` 归指标实例层。
2. ✅ **元数据 ast.parse 静态抽取 + mtime 缓存**（NAME/DESC/PARAMS/CAPS，**后补 IDENTITY**——§6 v2 引入的板锁身份键声明，同属"模块顶层字面常量"族，一并静态抽取），列目录永不 exec。
3. ✅ **caps 显式声明**：脚本顶层字面 dict `CAPS = {"backfill": ..., "symbols": ..., "ticker": ...}`；引擎加载校验"声明 ⇒ 对应实现存在"（backfill⇒main 约定签名显式声明 until 参数；symbols⇒def list_symbols；ticker⇒def ticker），不符报 `CAPS_MISMATCH`；不写 CAPS 视为无任何能力（硬切，内置脚本补行，用户旧脚本 warning）。
4. ✅ **PARAMS 收紧为模块顶层字面 dict**。

caps 字段含义备忘（各门控一个产品功能）：
- `backfill`：main 接受 `until` → 图表左滚自动补更早历史（动词 `backfill`，§4 改名自 load_history）；
- `symbols`：`list_symbols(query)` → 标的搜索框列源（P1；§7.1 起=搜索索引入场券）；
- `ticker`：`ticker(params)` → 自选表实时报价（P2），无则回退末根 K 线 close。

list_scripts 返回：`[{id, kind, source, display, desc, params, caps, identity}]`（**与 §8.1 对齐：identity 键列表必须暴露**——AI 配置时要知道哪些参数构成板锁身份），同喂 AI 选脚本（desc+caps 驱动）与前端目录显隐。

---

## 四、K线来源与接口换语义（✅ 2026-09-18 已达成一致，含一轮自我修订）

（小议题清单对账（笔记内部编号）：1 binding✅ → 2 指标实例✅ → 3 symbol 结构✅(§6) → 4 接口重排✅ → 5 WS✅ → 6 持久化✅ → 追加 §7 前端交互✅ → §8.7 agent REST✅。⚠️ 物理节序 §6 插在 §5 前（插入所致），讨论时序 4→5→6→7→8，收口重梳时以时序重编号）

### 4.0 核心哲学（用户提案"一切皆脚本"，全体通过）

> **K 线真相层严格，指标结论层自由。**
> 图上每一根 bar 必须可溯源到"某脚本配方+某参数"并可重放重建；原始数据直灌通道（push_ohlcv、load_csv）**永久出局，不进 MCP 也不进未来规划**。CSV=内置 `datasource/csv` 脚本（params.path——self-hosted 场景文件本就在服务器，无需上传通道）；AI 手头的原始数据=内嵌"固定数据脚本"（once）或**脚本自拉数据（更可取：新鲜+可重放）**。
> 指标侧不跟进：`add_indicator` 的 values 直喂保留（AI 的分析结论/手绘线/回测曲线本就是时点快照，套脚本外衣是形式主义）。

### 4.1 槽位配置（概念词 binding，接口词 kline_source）

- 统一抽象：图上数据对象 = **可重放配方的物化** 或 **冻结 blob**。
- K 线槽位配置：`{script: "datasource/ccxt_binance", params: {...}, mode: poll|once, poll_s?}`——**仅脚本单生产者**。
- 指标槽位配置（不对称）：无 poll 概念（派生计算，K 线一动自动重算），两态=script recipe 配方 / values 冻结 blob。
- **铁律**：配置与运行时状态分离（last_error/bars/next_due 挂槽位 status 不进配置）→ 配置永远 JSON 可序列化（v0.5 持久化白捡）。
- 槽位配置**唯一性**：每槽 1 个活动配置，新声明=替换（poll 切换即退订）；script/params 变→自动重拉一次，仅 poll_s 变→不碰数据。

### 4.2 接口换语义映射（终版）

| 旧 | 新 | 语义 |
|----|----|------|
| `set_datasource(board,tf,path,params,poll,indicators)` | **`set_kline_source`**（REST `PUT /board/{b}/tf/{tf}/kline_source`） | 祈使→**声明式**：幂等可重发"此槽位今后=此配方"；**剥掉 indicators 打包参数**（数据与计算分家） |
| `get_datasource` | `get_kline_source` | 读槽位配置。**REST-only，不进 MCP**（§8.1 判决：overview 已含锁与槽摘要） |
| ~~`delete_datasource`~~ | ~~`delete_kline_source`~~ | ❌ **本行作废（§6 红利）**：锁死换源后"断来源"=伪需求；停轮询=poll_s 改操作参数；配错源=删板重建 |
| `run_script`（save_as 落盘） | `run_script` **砍 save_as** | 窄身为**无状态执行器**：跑了还结果、图上不留痕；将来回测"先看后落"正需此道 |
| `push_ohlcv`（REST /api/ohlcv） | ❌ **永久出局** | 违反一切皆脚本。（v0.3.1"不进 MCP"旧决议作废→曾拟升格→终态出局，本笔记唯一三次翻转项） |
| `load_csv` | ❌ 出局，被 `datasource/csv` 脚本取代 | 同上 |
| — | **新增 `save_script(id, code)`** 进 MCP | 写 custom 目录、同名更新；AI 脚本生命周期闭环：list(发现)→save(编写)→set_kline_source/add_indicator(挂上)→backfill/refresh(复用) |
| `add_indicator` 三件套 | 不换、不加 | values 直喂与 script 配方二分=新模型原生；script 参数换 id 格式 |
| `load_history` | **`backfill`** | 与 `CAPS.backfill` 同词：徽章声明能力、动词使用能力；实现=重放配方+until |
| `refresh_timeframe`/`refresh_indicator` | `refresh`（参数定作用域）或 REST 兜底 | 重放配方 |
| （指标落盘旧路）run_script save_as=indicator | `save_script("indicator/x") + add_indicator(recipe)` | 脚本可复用、可见、可进目录 |

术语分层（防再次错位）：**kind 层**=datasource/indicator/strategy（脚本分类学）；**接口层**=kline_source（人与 AI 的思维模型）；**数据层**=ohlcv（bar 字段与契约参数 `main(params, ohlcv)` 不动）。

REST 风格决议：声明式=PUT、动作=POST、删除=DELETE，动词与 HTTP 语义对齐；`/api/indicator/update/{name}` 这类杂交路径 v0.4 顺手清理。

### 4.3 演化轨迹（防收口误捡旧结论）

- binding 三模式(poll/once/push) → **两模式(poll/once)**，push 死于"一切皆脚本"；
- 接口名 `set_binding` 提案 → 用户质疑 → push 死后 binding 失去抽象必要 → 定名 `kline_source` 三件套；
- push_ohlcv：v0.3.1 不进 MCP → 本轮曾拟"撤销旧决议升格" → 用户提案后**永久出局**；
- load_csv：曾拟"归一为 push 型 binding" → 出局，CSV 脚本化。

### 4.4 遗留到后续议题

- ~~symbol 与 kline_source.params 的关系~~ → **§6/§7 终裁**：**board 无 symbol 特殊字段**，存储=source_lock 的 identity 快照（含 symbol 键与否由脚本 IDENTITY 决定）；"一等公民"为体验级（铭牌/搜索/徽标显示 identity.symbol ?? NAME ?? id）。~~board.symbol 一等字段~~（本节曾误记 v2 为独立字段，已按 §6 连锁红利更正）；
- save_script 的权限边界（AI 可覆盖 builtin? 已定不可——写接口只开 custom）、脚本版本号/git 化 → 收口时再议；
- 新 WS 事件（source 变更广播）→ 议题"WS 协议"，**已挂起（用户：7/8/9 缓议，等模型定稳，防二次返工）**。

## 六、一标的一板（✅ 2026-09-18 定案：**锁模型=v2**，v3 枪毙归档）

**用户提案**：board 只绑死一个标的；board 仅两状态——未指定数据的初始态 / 已指定态；**一旦指定不可改变**；要画新数据必须新建 board。

小一定性：**采纳，且这是全模型最锋利的一刀**——"换标的"是系统里唯一摧毁价格坐标系的场景，模型层禁掉它 ⇒ §0 归档器、(board,tf,symbol) 归档键、§5 归档半句、§4 "params.symbol 约定论"全部**整块蒸发**（不是解决，是不存在了）。board 语义从"可擦写画布"（仿 TV）变为"某标的的分析现场"——与 AI walkthrough（切现场=switch_board）天作之合，比模仿 TV 更 AgentKline。

### 连锁影响（已在各节划线，汇总）
- §0：归档决议作废；自选表点行改"跳转已有 board / 无则新建"（细则见 §7）；"作用整板"由模型天然成立。
- §4：identity 快照成为标的存储唯一形态（见 §4.4 修正与 §7.1 二元组定理）；kline_source 的幂等重声明价值=**操作参数可重声明**（身份撞锁则 SOURCE_LOCKED），v2 定案。
- §5：归档器退役，recipe"跟 K 线自动重算"仍有效。
- 新代价（诚实记账）：多标的浏览=多 board 泛滥 ⇒ **board 管理由自选栏吸收（§7 核心洞察）**，重命名/检索/删除残余需求仍列 P2；画错标的=删板重建（缓解：操作参数与数据家族脚本分片不受锁，真正锁死的只有 script+identity）。

### 边界裁定与锁模型演化（2026-09-18，最终轮）

- ✅ **边界①**：锁定时机双路并存——`create_board(symbol)` 建板即锁；空板首配 kline_source 时锁定。
- ✅ **边界③**：随锁模型溶解（无换源场景则无"换源分析层命运"问题）。
- **锁模型演化**（留痕）：
  - v1（用户原话）：锁"脚本+symbol 参数"；
  - v2（合并版）：`IDENTITY=[...]` 脚本声明身份键 + **板锁 {script_id, identity 快照}，全槽全等校验**；
  - v3（小一两层锁提案）：❌ **用户以"复杂别扭"退回，小一复核后枪毙**——公共键校验是关系型规则，认知/文档/实现成本永久背税；其解决的真需求仅"实时+回测混合板"一种，而混合现场本就该是两个板（walkthrough 切板哲学）。
- **✅ 定案=v2（09-18 用户终审："回退 v2"）**：板锁 `{script, identity}` 全槽全等，once/poll 一视同仁；操作参数（非 IDENTITY 键+poll_s）自由。
  - 决定性论据（用户点破）：**离线脚本作者是 AI，save_script 零成本守纪律**——架构自由度只花在主体改不了东西处（交易所源/用户文件）；多面板=**数据家族脚本**（一脚本多数据集，params 分片，槽名自由）。
  - 场景自检：在线多周期 ✓（interval 注入）；train/valid 双面板 ✓（dataset 参数）；CSV 多面板 ✓（csv 脚本 IDENTITY 不含 path，path 是操作参数——上轮"csv 撞锁坑"系坏声明，规范即解）；多区间回测 ✓（不锁 start/end 时多槽各给区间）；混合板 ✗→该开两板。
  - 三个落地义务（纪律成文）：①脚本指南/skill 新增"数据家族脚本"范式；②save_script docstring 内置离线数据脚本标准模板；③SOURCE_LOCKED 报错文案即教育（"多面板用同一脚本+不同操作参数，或新建画板"）。

### 连锁红利（v2 定案即生效）

- board 无 symbol 特殊字段：存储=source_lock 快照，"一等公民"落体验层，§0/§4 symbol 存储之争清零；
- **delete_kline_source 退役出局**（换源被禁⇒断来源=伪需求；停轮询是操作参数调整；配错源=删板重建）——§4.2 映射表该行作废；
- SOURCE_LOCKED 报错文案统一引导"新建画板"。

### 议题改排追记（用户指示→已兑现）
- ~~接口重排 / WS 协议 / 持久化 三项挂起~~ → 模型定稳后已于 §8 一次性过案（含追加的 agent REST 去留=⑩）。

## 七、前端交互逻辑（✅ 2026-09-18 全案收口：§7 骨架+7.0 面板+7.1 定理+7.2 四帖）

**用户问**：一标的一板下，TV 式自选栏是不是失去意义了？

**小一定性：没失去，是转岗。** 四零件拆解：①行情雷达——无损且更刚需（扫篮子与板数无关）；②换图快捷键——唯一被模型杀掉的功能，替代动作="点行=进入/发起现场"（导航，非操纵）；③搜索入口——无损；④分组——无损。

**核心洞察：自选栏与一标的一板互相成全**——上轮 v2 记账的"board 泛滥 ⇒ 板管理升 P2 必做"成本，恰好被自选栏吸收：**行=板入口、symbol=板名（天然重名治理）、篮子=分组**。没有雷达，泛滥是灾难；有了雷达，泛滥变秩序。产品结构定型为：**自选栏=雷达屏，board=标的现场；雷达发现目标→进入现场**。

交互骨架（对 TV 截图改三处）：
1. 行加"现场徽标"：●=已有 board、●②=多现场（同标多景合法：技术面板/归因板）；无徽标=无板；
2. "进新现场"三步流（P1 主路径）：选标的→选源（CAPS.symbols 命中的源，智能默认+一步确认，锁不可变需在 UI 被有意识经历）→建板即锁+锁提示。〔§7.1 后修订：选源步塌缩进搜索结果行，点行即建板即锁；"锁的有意识经历"改由身份证卡（7.2-A）与 SOURCE_LOCKED 一键改道（7.2-B）承接〕；
3. Symbol Corner 降级为只读"铭牌"：`BTC/USDT · ccxt_binance · 🔒`，点击只给"看源配置/去雷达加自选"，不提供换标的（断 TV 惯性）。

待拍板：①点行三态分发（无板三步流/单板直跳/多板弹列表）✅已认可 ②选源步省略度 ③搜索行带徽标 ✅已认可。

### 7.0 周期槽=数据面板（✅ 补录：周期面板讨论轮决议，笔记曾漏录）

周期槽语义挑明（不造"子画板"新概念）：**在线板**面板名=interval，params 由系统自动注入（identity+interval）⇒ **用户可手工加周期，无需 AI**（web 端口开 user_write 级 set_kline_source 发起权）；**离线板**面板 id/显示名自由、params 创建者自由给，配置时校验 identity 与板锁全等（v2）。IDENTITY 即责任声明：不锁区间者可多面板分片，锁者一板一数据；backfill（until=调用参数）不受锁，现场可自然生长。

（§7 原三问判决：①点行三态分发 ✅；②选源步 → 被 7.1 红利消解="点结果行=建板即锁"一步完成；③搜索行带徽标 ✅。）

### 7.1 标的身份定理与搜索流（✅ 2026-09-18 四点全案通过：二元组定理/标的优先行内选源/list_symbols 可选=索引资格/TTL 缓存索引）

用户问：源怎么知道提供哪些标的？list_symbols 必须实现？命名冲突先选源还是先选标的？

小一融合方案（待拍板四点）：
1. **定理：标的 = (源, 裸符号) 二元组**。v2 板锁 {script, identity} 已隐含 board 随源走；**不引入"统一标的"命名空间**（ccxt 归一化是尽力翻译非权威命名局；养别名映射表换伪聚合需求不值）。同物跨源对照=多板/自选表多行。
2. 搜索 UI：**标的优先+结果行自带源身份**（`BTC/USDT|Binance现货|价` 每行=完整二元组），否决"先选源后选标"两步式；一步完成源+标的选择；规范化显示名=list_symbols 可选返回字段（display），只进显示层不进身份层。
3. `list_symbols` **维持可选**：CAPS.symbols=搜索入场券（进索引可被搜到）；无徽章源仍合法当取数器（AI 直配 + 用户高级输入 `@源名 裸符号`）。
4. 索引策略：首用全量拉+本地缓存+TTL 日级刷新+手动刷新按钮；**搜索永不穿透打交易所**。
- 红利："选源确认步"取消——三步流的第二步塌缩进搜索结果行；现场徽标 ● =查"board.source_lock==该二元组"，模型/UI 零缝隙。

### 7.2 锁与肌肉记忆的摩擦面·四帖（✅ 2026-09-18 全案通过 A/B/C/D）

- **A 铭牌=承接面**：点 Symbol Corner 弹"板身份证"卡（source_lock 全展示+周期槽列表+底部醒目"进入新现场"搜索入口）——TV 换标的手被重定向到建板，锁的形态在建板前就被用户见过一次。拒绝点击=最烂应对。
- **B 撞墙即路标**：SOURCE_LOCKED 一律附"用此配置新建画板"一键改道（被拒配置自带新现场全部要素）；MCP 侧返 `{"error":"SOURCE_LOCKED","suggestion":{...}}` 教 AI 见即从。**明确不做"克隆板"**（分析层锚旧坐标系，克隆=移植错误；recipe 可新板重建）。
- **C 用户侧无空板**："新建画板"按钮=直接进搜索流建板即锁；初始态为 AI 专属（裸 create_board 占位后首配锁）。连带改两处旧规则（入收口清单）：右键"新建画板"→"进入新现场"；"删光自动补空板 board_1"→"删光落引导页（大搜索框）"。
- **D 成对导航+首启**：身份证卡加"在雷达中定位"（板→雷达互钉）；§0 "hover ↗ 新画板"旧交互正式并入点行三态分发；全白户一次性引导浮层（搜索→建现场→AI 分析，三句话）。

> 📐 本节的视觉样式定稿（自选栏面板/搜索下拉/板身份证卡/撞锁 toast 四张线框图）随收口搬入**正式文档 `v0.4-需求与改动点.md` §5.5**——聊天里的 ASCII 样稿以此为归处，写码会话看施工单即可。

## 五、指标实例模型（✅ 2026-09-18 已达成一致）

实例字段全貌：`inst_id + kind(recipe|blob) + script/params(recipe) + tf_scope(recipe) + target(主图|副图x) + display_name(默认 label(params) 可覆盖) + style 等渲染配置`——§3 的 label 归位、副图归属一并落定。

**拍板结果**：①✅ inst_id：AI 传名撞名报错、不传自动 `macd_2` 式；②✅ blob 不接 scope，传了报错。

### 5.0 考古（当年为什么 board/timeframe 二分）

2026-08-25 立项原话（开发笔记）：**"脚本自算的指标只要 K 线就能画、不关心时间周期 → 应作用于整个画板；非按 K 线实时计算的指标 → 只应在本周期生效。"** ——即本轮用户提出的一模一样的洞察。定性：**方向对、翻译半途而废**——scope 直觉没有升格为统一实体模型，被直接摊派成三本户口（tf.indicators / tf.dynamic_indicators / board.board_indicators），造成身份碎裂（痛点 A/B/C 见诊断轮）。

### 5.1 定案方案（✅ 全案采纳，拍板记录见节首）

- 统一实例实体：`IndicatorInstance`（board 级登记，inst_id 把手），两种血统：
  - **recipe 型**：script+params+scope(board|timeframe)，物化随 K 线自动重算；
  - **blob 型**：无配方，values 即全部，**天然钉死单周期**（scope 对它不是选项，是存在性推论）。
- 存储收敛：三本户口 → **实例登记处(board) + 物化缓存(per tf)** 两层，与 kline_source 的"配置/物化分家"同构。
- **锚定决定命运**（blob 保鲜期规则）：锚定计算的跟 K 线走（recipe 自动重算）；~~锚定时空坐标的跟标的走（blob 与 markers/划线同族按 (board,tf,symbol) 归档恢复）~~ → **§6 作废归档器**：一标的一板使"换标的"不存在，坐标系摧毁场景被模型层禁掉；"跟 K 线重算"半边仍有效。
- 拍板结果：①✅ inst_id：AI 传名撞名**报错**（引用可把握），不传自动生成 `macd_2` 式（前端友好）；②✅ blob 不接 scope 参数，传了报错。

---

## 八、接口重排·端口矩阵·WS 事件·持久化验收·REST 去留（⑦⑧⑨⑩ ✅ 2026-09-18 全案收口，判决明细见 8.5/8.6/8.7）

### 8.1 MCP 工具映射表（现 33 → 拟 37）

**改名/换语义（4）**
| 现 | 新 | 说明 |
|----|----|------|
| set_datasource | **set_kline_source** | 声明式幂等；锁校验，撞锁返 `SOURCE_LOCKED + suggestion{create_board…}`；剥 indicators 打包参 |
| load_history | **backfill** | 与 CAPS.backfill 同词；until=调用参数不受锁 |
| run_script | run_script **窄身** | 签名→{script,params}→返回结果不落盘；save_as/indicator_name/scope 三参全删 |
| list_scripts | list_scripts **payload 升级** | {id,kind,source,display,desc,params,caps,**identity**}——identity 键列表必须暴露（AI 配置时得知道哪些参数构成身份） |

**新增（4）**
| 新工具 | 理由 |
|--------|------|
| **save_script(id, code)** | 只写 custom；**保存即校验** CAPS/IDENTITY/PARAMS 字面合法性，当场报错给 AI 反馈（不拖到启动扫描） |
| **search_symbols(query)** | AI 也要把用户自然语言"看看大饼"解析成 (源,裸符号)；结果行含 ●板徽标（与 UI 同源同索引） |
| **get_watchlist / set_watchlist** | 声明式整包替换（set 动词系）——AI 与用户在雷达上平权。**✅ 09-18 判决：开** |

**换参数语义（4）**：add_indicator/delete_indicator/update_indicator/get_indicators —— `name`→`inst_id`（撞名报错/不传自动生成；blob 拒 scope）；get_indicators `names=`→`instances=`。

**payload 调整（不动签名）**：create_board（+symbol/source 建板即锁；裸板 AI 专属）、create_timeframe（在线板只传 interval→系统自动配源；离线板自由面板参数）、overview（数据源摘要→source_lock+槽状态；指标元信息 inst_id 化）、list_boards（+identity 显示）。

**原样保留（21）**：delete/switch_board、list/delete_timeframe、switch_timeframe、get_current_view、set_view_range、create/delete/list_subplot、set_markers/get_markers、add/update/delete/list_drawings、take/get_snapshot、list_skills/load_skill（⚠️ 但 script-authoring **skill 内容**要改版：数据家族范式+IDENTITY/CAPS 规范+save_script 闭环——落地义务①）、get_kline。〔体检修正：原文误记"17"且 list_boards 被 payload 组与本组双计，去重后=21〕

**不加（2，✅ 09-18 判决锁死）**：`get_kline_source` 进 MCP（overview 已含锁与槽摘要，日常够用，REST 兜底）；`get_quotes` 进 MCP（AI 要价读 get_kline 末根即可，quotes 是展示品）。

### 8.2 REST 端口归属矩阵（web :8765 免鉴权 / agent :8766 Bearer）

| 端点 | web(user) | agent | 备注 |
|------|-----------|-------|------|
| `PUT/GET /board/{b}/tf/{tf}/kline_source` | ✅（用户加周期/调参） | ✅ | v0.4 用户自助核心开权；撞锁双向同错误 |
| `POST /api/board`（带 symbol 即锁） | ✅（进新现场） | ✅ | 裸板创建 web 不暴露（用户侧无空板 C 帖） |
| `GET /api/search?q=`（索引） | ✅ | ✅ | TTL 缓存，永不穿透 |
| `/api/watchlist` GET/POST/DELETE 行级 | ✅（前端细粒度 CRUD） | ✅（MCP set 整包） | 多浏览器窗口靠 WS 同步 |
| `GET /api/quotes`（快照兜底） | ✅ | ✅ | 主通路是 WS 推 |
| `save_script` | ❌ | ✅ | 人肉写脚本暂不开 web（将来脚本编辑器再说） |
| `DELETE kline_source` | ❌ 退役（B 帖） | ❌ | 停轮询=改 poll_s |
| `POST /api/ohlcv`、`/api/load-csv` | ❌ **永久出局**（§4） | ❌ | 一切皆脚本 |
| view 上报 POST /api/view | ✅ | （读✅） | 现状不动 |
| 其余读/skills/快照/划线/标记/副图 | 现状分组维持 | 现状 | manage 双端口组沿用 v0.3.1 方案 |

### 8.3 WS 事件表（⑧ ✅ 已按 8.6 定案信封执行）

- **信封=标准封套** `{v, seq, ts, type, payload}`（~~初稿曾荐维持平铺，用户终审推翻，见 8.6~~）；下表事件业务字段一律入 payload。
- 改 payload：`indicator_add/update/remove`→inst_id+recipe 摘要；`ohlcv_update` 不变。
- 新增：`kline_source_set`（配置变更广播，web/agent 发起都推，前端锁提示同源）、`board_locked`（建板即锁/首配锁）、`watchlist_changed`、`quotes_update`（服务端分组节流推）、`scripts_changed`（save_script 后刷前端菜单）。
- 语义规则：**广播先写状态后推事件**（沿用 v0.3.1 set_view_range 的"同步写再广播"经验，杜绝读后写竞态）。

### 8.4 持久化留缝验收（⑨）

- **可持久化白名单**：boards{source_lock, tf 槽配置(script/params/poll_s), 指标实例定义（**blob 的 values 算原件进持久化**）, subplots, markers, drawings}、watchlist[]、config。
- **不持久化**（派生/会话）：ohlcv 物化、recipe 指标物化缓存、搜索索引（重建）、quotes 缓存、current_view、snapshot 文件。
- 自检闭环 ✓：once 槽数据是"脚本配方物化"（一切皆脚本），**不存 bar 也能全树恢复**——load config → 重建 poller → 重放 once 槽 → recipe 指标自动重算。持久化 v0.5 拿到的是一套"配置文件"而不是"数据库"，正是两分法的红利。

### 8.5 净变化摘要（拍板锚点）

MCP 33→**37**（+save_script/+search_symbols/+get_watchlist/+set_watchlist；改名 2、窄身 1、payload 升级 1、inst_id 换义 4、拟不加 2 待翻案）；REST：+kline_source(PUT/GET) +search +watchlist +quotes，−push_ohlcv −load_csv −delete_datasource，web 端口 user_write 显著扩容。**判决（2026-09-18）**：❓1 watchlist 开 AI 权 ✅；❓2 get_kline_source/get_quotes 不加 ✅；❓3 WS 信封 → **✅ 用户推翻小一荐：换标准信封**（8.6 定案）；❗4 web user_write 扩容 ✅ 确认，**未来必加登录体系**（web 写端点=登录挂载面，产品承诺级）。

### 8.6 WS 统一信封（✅ 2026-09-18 用户终审：换标准信封，趁大版本硬切一并改）

小一原荐维持平铺，**被用户驳回——驳回成立**：信封=协议级破坏，唯一大版本窗口错过永贵。定妆格式：

```json
{"v": 1, "type": "...", "seq": 42, "ts": 1758219000123, "payload": {...}}
```

- `v`=协议版本（为"改标准"留改标准的余地）；`seq`=每连接自增（排障用，**不做 ACK**，恢复模型仍是重连重拉 init）；`ts`=服务端毫秒（全系统毫秒统一原则贯彻）；业务字段全进 `payload`；
- `init`/`pong` 同款式无特例；前端 switch-by-type 保留、读字段改 `msg.payload.x`；旧平铺硬切不留兼容。

### 8.7 agent 端口 REST（✅ 2026-09-18 用户终审：保留薄镜像）

判决=荐案通过：**MCP 为主契约（docstring 单一真相），agent REST=同组 route 薄镜像**（web 永远 REST ⇒ route 组必养，agent 挂组边际成本≈0；纯 REST agent=用户 v0.3.1 亲留的门、e2e 跑 REST 两个口子继续有效）。防漂移三件套立为工程义务：①**统一注册装饰器**（一个 service 动作一次注册、双输出 MCP tool+REST route）；②e2e 新增"两表面一一对齐"断言（tools/list ↔ 路由表 diff 为空）；③API 文档由注册表生成，手写只留叙述。若当年选择砍：代价=e2e 全重写 MCP 客户端协议+纯 REST 场景作废——已否决。

---

## 九、全文档体检记录（✅ 2026-09-18，用户令"查不一致"）

发现并修复的钉子（防复发：正式文档以本节修复后状态为准）：
1. **§4.4 "board.symbol 一等字段" vs §6 红利"无 symbol 特殊字段"**——正面矛盾，按 v2+7.1 终裁决更正 §4.4（存储=source_lock.identity 快照，无独立字段）；§6 连锁影响行同步清掉 v1 残留句；
2. **§4.2 delete_kline_source 行仍作为有效决议**——已被 §6 判退役，表内划线作废；get_kline_source 行补"REST-only 不进 MCP"（§8.1 判决）；
3. **§8.3 "不换信封" vs §8.6 定案换**——8.3 按 8.6 更正（用户推翻小一荐的历史留痕）；
4. **§3 元数据族缺 IDENTITY、list_scripts 返回缺 identity**——补录（IDENTITY 归 ast 抽取族，返回结构与 §8.1 对齐）；
5. **§8.1 "原样保留 17"计数错**（list_boards 双计）——更正为 21；
6. 状态滞后帽子清理：§7/§8 节头→✅、§5.1"待拍板"、§6"待用户点头"、§4 对账行过期进度、议题改排段已兑现注、§0"交互细节重议"指向 §7、§7 骨架三步流标注 7.1 塌缩修订、caps 备忘旧名 load_history 注记；
7. 节序错位补注：物理 §6 在 §5 前（插入所致），已在 §4 对账行声明，收口重梳时按讨论时序（1分类→2存储→3元数据→4来源→5指标实例→6一标的一板→7前端→8接口）重编号。

## 十、性能与规模（✅ 2026-09-18 三案全过：传输增量化/计算尾窗 max_window=5000/护栏 max_bars_per_slot=50000，切走不停更维持，客户端 LRU 与列式存储明确不做）

### 10.0 现状代码实锤（09-18 体检）
后端：所有板×周期 bars 全量驻留内存（切走**不停更**——现场模型命根子，AI 可读任意板/切回即新鲜）；轮询 `_merge_ohlcv` 整表合并→**指标全表重算→WS 整表广播**（datasource.py:99 def `_merge_ohlcv`、:155 调用点；service.py:~104 `_bc` 全量广播）；backfill 同款。前端：`state.ohlcv` 单槽只缓存当前视图，切换靠 switch 消息随带全量 get_state 重拉，**非当前周期的广播照单全收再丢弃**（隐藏浪费：每拍×全量）。

### 10.1 风险量化
日常（≤5000 根×几十板）无感；悬崖 A=大离线 once（52 万根 1min×1年：驻留 ~150MB/槽+init 几十 MB JSON+渲染秒卡）；悬崖 B=全量广播×高频轮询×连接数（增量 1 根广播 5000 根，浪费倍数=bar 数）。

### 10.2 业界对照
TV：客户端窗口化（首屏~2k+左滚分页+LRU 淘汰重拉）+ delta 推送 + 服务端仓库/LOD 聚合；券商页=订阅式增量；LWC 官方=首次 setData 后 series.update 逐根。

### 10.3 小一案：存储照旧，砍三处放大（待拍板）
1. ✅拟 **传输增量化**（v0.4）：ohlcv_update 只推差量 bars；前端 applyDataUpdate/timeIndex 增量底子现成；init/切换才全量；
2. ✅拟 **计算尾窗**（v0.4）：指标重算喂 max_window 截尾（荐 5000）+warmup；脚本指南注明"长记忆参数勿超窗"；
3. ✅拟 **上限护栏**（v0.4）：max_bars_per_slot（荐 50000，LWC 半保守）越界截最旧+dropped 回报（markers 同款姿态）；save_script 文件大小告警；专防 AI 手滑；
4. **明确不做**：客户端 LRU 窗口重拉、numpy/parquet——self-hosted 单用户护栏内绰绰有余，过度工程否决。
- quotes 天然小包无忧，与 kline 轮询同调度器合并节流即可。
- 待拍：①三件套进 v0.4 范围 ②50000/5000 两个数 ③"切走不停更"维持确认。

## 收口清单（讨论结束后做）

- [x] ~~把本笔记重梳为正式《v0.4 需求与改动点》文档~~ → **✅ 2026-09-18 已产出 `docs/process/v0.4-需求与改动点.md`**（十二节：版本叙事/设计哲学/R1-R8 需求/改动清单/DoD/否决清单/开放项）。冲突时以正式文档为准，本笔记退位为决议依据与演化留痕档案。
- [ ] 盘点接口破坏面：**以 §8.1/8.2/8.6 终版为准**（MCP 33→37；set_datasource→set_kline_source PUT 风格、**无 DELETE 端点**[§6 退役]、run_script 砍 save_as、load_history→backfill、push_ohlcv/load_csv 出局、indicators 打包参废除、新增 save_script/search_symbols/get_watchlist/set_watchlist、refresh 收拢、WS 全量换标准信封[8.6]、REST 杂交路径清理、薄镜像三件套[8.7]、e2e 全重写适配）
- [ ] 文档连锁更新盘点：脚本编写指南.md、skills/script-authoring.md（CAPS/PARAMS 字面 dict/id 格式/目录三层双根）、API 文档、开发文档路线图、tools/test_e2e.py 全量适配（硬切）
- [x] ~~与 P1/P2/P3 功能分期对表~~ → **✅ 2026-09-18 版本切分定案（用户裁决）**

| 版本 | 内容 | 依据 |
|------|------|------|
| **v0.4.0** | §1–§8 全模型重构 + §10 性能三件套 + **P1**（搜索建板/铭牌/身份证卡/SOURCE_LOCKED 一键改道/数据家族脚本与 skill 改版/内置脚本改造） | 破坏面同源，一次引爆 |
| **v0.4.x** | **P2 雷达**（watchlist+quotes+行徽标+三态分发）+ **分组**（用户从 P3 上提——已有方案脉络、随雷达自然长大） | 零协议破坏的增值贴 |
| **规划池（0.5+，未定版号）** | 持久化、登录体系、L2 沙箱、画图扩展、回测（strategy 转正） | **构想阶段，不进版本号**；0.4.x 交付后另开规划轮定 |

裁决原则（用户）：**排产看方案成熟度**——本笔记十一节聊透的才配版本承诺，剩下的 0.4.x 之后统一规划。登录体系虽在池里，web 写端点=登录挂载面的产品承诺不变（§8.5 ❹）。

**0.4.x 带内排期细则（✅ 2026-09-18 用户全案通过小一构想）：**

- 版本号纪律：大版本=破坏性契约变化；0.4.x=向后兼容增量（"和平时期"，协议/存储/签名不动）；补丁不单独发、攒批随下个 0.4.x 带出（沿用老约定）。
- **0.4.1 =「完整雷达」一刀**：watchlist CRUD + 面板 UI + quotes 轮询器（分组批量/回退末根 close/折叠暂停）+ quotes_update/watchlist_changed 事件 + 三态分发。切在价值闭环（有列表必有价），不切工作量。**watchlist 结构第一天即 groups[]→rows[]（默认组"观察"）**，0.4.2 免迁移。
- **0.4.2 =「分组」**：组 CRUD/移组/折叠（折叠组暂停轮询=§0 决议组粒度复活）。
- **0.4.3 = 补丁预留位**（攒批收口）。
- **工具数分带对号（§9 体检新漏网，重梳执行）**：v0.4.0 出厂 **35**（33+save_script+search_symbols）；0.4.1 起 **37**（+get/set_watchlist）；REST 矩阵与 WS 事件表同步按带标注。
- P1 留 0.4.0 重申：重构必须配可见新价值，开发内部排链（脚本体系→锁→搜索建板→性能），发版整块收口。
- [ ] 内置脚本改造清单：ccxt_binance_btc → 参数化 datasource/ccxt_binance（symbols/ticker/backfill 三徽章、IDENTITY=["symbol"]）、mock → 声明 CAPS、新增 datasource/csv（**IDENTITY=[]或["symbol"]，path 归操作参数**，防板锁误吞 path）
