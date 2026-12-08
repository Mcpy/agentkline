# vela-regression 版本绑定
- 当前基线：@luxalgo/vela **0.10.19**（2026-11-26 升级；npm 发布 2026-11-24）
- sha256（dist/vela.global.min.js）：3525e72473a8e45d22d0347238267e17c2f309561ca03cbe063223af601c7160
- sha256（dist/vela.global.js）：2261c93b3d60daa26bdf3907e369f84e2fbea7899e188921599abf58824fd669
- 前任基线：0.8.4（sha 4071c32b8cb65e5b75eefb5a6973babc1a90b3f875e44b7d5dad32be181a606f，见 evidence-0.8.4.md）
- 0.10 关键变化：UI kit 拆为 `@luxalgo/vela-ui`；`linear-regression` 拆为 `lsma` + `linear-regression-slope`；中文等 19 语言；`panes.setHeightWeight` 公开；主题 token / CSS 级联层。
- 纪律：锁契约不锁版本号；升级=重跑 **p1–p10** 十点回归（p8=emit 视觉口 bands/circles，p9=每实例 emit 组 + priceLines + 隐藏 anchor，p10=原生画线子系统：工具栏/flyout/交互放置/设置浮层/撤销/多类型序列化）；绿=用新版，红=修 vela_adapter.js，修不绿=回退。
- 0.10.19 回归注记：p10 用 `run_p10.py` 驱动 A–G 全绿；p9 A1/A2 仍是已知 `addNativeIndicator(type,{id,title})` 不生效；存证见 `evidence-0.10.19.md`。
