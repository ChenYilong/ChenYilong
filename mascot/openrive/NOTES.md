---
title: mascot OpenRive 版本记录
date: 2026-12-21
tags: [mascot, rive, openrive]
source: https://github.com/UpstandPlatform/OpenRive (读取时 commit 5577506)
---

# mascot — OpenRive 版

> **已废弃 (2026-12-22): 非牛仔版 `mascot` 不再更新，见 `DEPRECATED.md`。标准角色是 `mascot_blue` (原名 mascot1)，当前版本 v14。**
> 改名只改了仓库里的文件和脚本；OpenRive 编辑器项目名 (`mascot1`、`mascot1c`、`mascot1-gestures-v10` 等) 是外部记录，保持原样。画板名仍是 `mascot`。

## 交付

- `mascot-openrive.riv` (= v3)，sha256 `2b4496b4249619378ee727d38ca7f6f766bcc23797735b7ac9c2a6533c2b967a`
- OpenRive 项目 `mascot` (id nRLMJfioSCEz)，用自己的图层重新搭建，未导入 Rive 套餐的导出文件
- 官方 runtime 实测：只有画板 `mascot`；50/400/2000 ms 左上角全透明 (无启动画面、无水印画板)
- v1/v2 只有左看的鼠标监听，是脚本 bug，保留备查
- v4 是错误版本 (把过渡帧误判为闭眼缺陷后的改动，闭眼时眼球上半露出)，不要使用；项目里的 y 关键帧已压回原值
- 闭眼保持帧实测：眼区黑色像素 0

## 运行时接口

State Machine 1；view model：`blink` `talk` (trigger)，`talking` (boolean)，`lookX` `lookY` (number，-1/0/1)

## 与云端版的差异

- 自动眨眼和自动说话是固定长循环 (16 s / 10.7 s)，不是随机间隔 (OpenRive 不支持随机过渡)
- 眼睛部件是预渲染 PNG (工具不支持新建渐变和羽化)
- 一个监听器名字是调试时的 `exp` (ZoneRight move)，功能正常

## OpenRive 缺失的功能 (MCP)

图片导入、图层排序、新增状态机图层 (以上 3 项在编辑器页面完成)；渐变/羽化；随机过渡

## 重建步骤

1. `scripts/make_layers.py <mascot 目录>` 生成 `layers/`
2. 新建空白项目，画板设为 1176×1800 并删除填充，在编辑器 Assets 页按顺序导入图层
3. 逐个 Send to back：lidline_l lid_l glint_l disc_l cover_l，右眼同序，mouth_open mouth_half mouth_rest brows body
4. 状态机面板添加 3 个图层
5. `scripts/build.py` 的 `main(<项目 id>)`
6. `scripts/or_mcp.py export <项目 id> <新文件>`

桌面版端口每次启动会变，用环境变量 `OPENRIVE_MCP` 指定。
build.py 修正监听器后没有从空白项目完整重跑过；本次的监听器由 `add_missing_listeners.py` 补齐。

## Skill

`openrive-create/embed/verify-animation` 已装到 `openrive/.claude/skills/` (仅本目录，遥测关闭)；未装 issue 上报和仓库贡献类 skill。

## 版本补充

- `mascot-openrive.v5-project-check.riv`：撤回 v4 后从项目导出的核对件，闭眼正常；交付件仍是 v3

## 验证补充

- 运行时 `@rive-app/canvas-single@2.61.0`
- `screenshots/look-result.json`：9 个方向鼠标跟随；`load-400ms.png`：加载 400 ms 整帧，无启动画面
- 最终文件 `blink` 触发器 10/10 闭眼
- 许可证 MIT；仓库内未发现导出时加水印的代码 (唯一提及是 docs/rml.md 称无需账号、无水印)

## mascot_blue 版本记录 (2026-12-21)

- 交付: `mascot_blue-openrive.v4.riv`, sha256 `7b8fc4d4d1c6c9b067fb89337f0881ade1c13ebe1a26de3c23b31f871ceec4d3`, OpenRive 项目 `mascot1c` (MEc0vIZw6x8C)。
- 旧版: `mascot_blue-openrive.riv` (嘴形取自 figurine), `.v2` (多嵌一张旧身体图, 弃用), `.v3` (画板高 1549 修正版, 嘴形仍取自 figurine)。
- 嘴部决定: 以 `assets/mascot_blue.png` 原图嘴形为唯一基准; rest = open = 原图像素, half = 下唇收窄 0.55。外框 (390,600)-(563,701)。
- 画板 934x1549 = 素材尺寸, 画板坐标即原图像素坐标。
- 重建: make_layers_mascot_blue.py -> 新建空项目 -> 画板 mascot 934x1549 去填充 -> 导入 15 层并按序置底 -> build.configure + layout + animations -> 界面加 3 个状态机层 -> connect_machine -> export。
- 脚本备份: `scripts/make_layers_mascot_blue.before-source-mouth.py`, `scripts/mascot_blue.config.before-h1549.json`; 旧图层 `layers-mascot_blue-figurine-mouth/`。
- 测试: screenshots/mascot_blue-v4/ (test-result.json, still/open/half/closed, mouth-overlay.png)。

补充 (2026-12-21):
- 鼠标跟随: 第一轮探针 9 点中有 1 次读错 (15,765 -> 1/1, 见 test-result.json); 一次未刷新页面的复测 9 点中有 1 次读错。之后两次干净重载扫描 36/36、54/54 全对 (look-sweep.json, 真实鼠标事件 0)。两次读错原因未确定。
- 画板由 934x1556 改为 934x1549。
- OpenRive 项目 `mascot1` (0omeSi3_d8u8) 导出后被改过 (换身体图、残留未用素材), 不能再复现 `mascot_blue-openrive.riv`; `mascot1b` 对应 v3, `mascot1c` 对应 v4。
- 仍有的缺口: 眨眼/讲话为固定循环; 眼睛为预渲染 PNG; 导入图片、排层级、加状态机层在界面完成; 修补过左拳和袖口的贴图块。

## mascot_blue v5 (2026-12-21): 静止闭合, 讲话张到原图大小

- 交付: `mascot_blue-openrive.v5.riv`, sha256 `56322364be229579ae439a7555fe8e8621364cb19d4c090193bf69849058c290`, 项目 `mascot1d` (1W8-LtY0sf9c)。v4 保留未改。
- 嘴: rest = 下唇抬到 0.22 (外框底 665), half = 0.6 (682), open = 原图像素 (701); 上唇、嘴角和宽度 390-563 不变; 黑线按原宽重描。
- 眉毛: 关键帧未改 (原本就是 open 帧上移, rest/half 复位); runtime 实测 open 时上移, 停止讲话后复位。
- 脚本: `make_layers_mascot_blue.v4.py` 是改前版本, 旧图层 `layers-mascot_blue-v4/`; 探针 `probe_mascot_blue_v5.js`, `look_sweep.js`。
- 测试: screenshots/mascot_blue-v5/。

## mascot_blue v6 (2026-12-21): 最终版, 取代 v5 (v5 静止嘴下唇有折角)

- 文件: `mascot_blue-openrive.v6.riv`, sha256 `1ed2131069de618707bd381ac2f315346e839dacd021c78c3ba7e4f596786f53`, 项目 `mascot1e` (JCSP2SbmD2dC)。v4、v5 保留未改。
- 改动: 闭合/半开帧改为 4 倍超采样, 上唇下缘曲线平滑; open 图层与 v4 逐字节相同 (对原图轮廓重合度 0.994)。
- 图层外框 (画板像素 = 原图像素): rest (390,600)-(563,663), half ..682, open ..701; 原图 ..701。
- 官方 runtime 2.61.0 (半尺寸截图放大测得): 嘴外框同上 (663/682/701), open 对原图重合度 0.961; 只有 mascot 画板; 四角透明; 眉毛 open 时 163-166, rest/half 166-170 (过渡), 停止讲话回到 170。
- 眨眼触发: 9/10, 28/30, 30/30 (合计 67/70, 漏测原因未确定; 对照 v4 30/30 一轮, 早前 10/10)。
- 鼠标跟随: 本版 54/54 (真实鼠标事件 0); v5 一轮 54/54 时有 2 个真实鼠标事件。
- 静止循环仍含固定讲话片段 (每 10.7 秒两次), 不触发 talk/talking 时嘴也会张到原图大小。
- 帧图: screenshots/mascot_blue-v6/mouth-rest.png (闭合), mouth-open.png (张开), half.png, closed.png (闭眼), mouth-overlay.png (原图 / 张嘴帧 / 叠加), compare.png, test-result.json, look-sweep.json。
- 脚本: `make_layers_mascot_blue.v4.py`, `.v5.py` 为旧版; 旧图层 `layers-mascot_blue-v4/`, `-v5/`; 测试 `probe_mascot_blue_v5.js`, `look_sweep.js`, `blink30.js`。

## 换装: 牛仔套装 (2026-12-22)

- `mascot-openrive.v6.riv`, sha256 `b20df8677331b0f7756d70ea7090654f740664bb28f3920b68a17091ebea5378` (底版: `mascot-openrive.riv`)
- `mascot_blue-openrive.v7.riv`, sha256 `b8b1e4efd8e4665724228a93db58fd43fa5250cf763dd95b014112e87e7f5e8b` (底版: `mascot_blue-openrive.v6.riv`)
- 造型: 牛仔外套 (翻领、胸袋盖、缝线、铜扣)、白色 V 领内搭、牛仔裤；鞋、手、头不变。全部自绘，无品牌标、后片标签或文字。
- 做法: 只重绘 `body` 图层 (`layers-denim/`)，替换底版 .riv 内嵌的这一张 PNG，其余字节不变。
- 重建: `imgvenv/bin/python -I scripts/make_outfit.py .`，再 `python3 -I scripts/swap_body.py <底版.riv> <原 body.png> <新 body.png> <新.riv>`。坐标在 `scripts/outfit.config.json`。
- 测试: `node scripts/outfit_test.js <rive.js 2.61.0> screenshots/denim` (无头 Chrome)。新旧文件同步逐帧 2347 帧，服装区域外差异像素 0；眨眼触发 10/10，9 点视线 9/9，只有 `mascot` 画板。
- 注意: OpenRive 编辑器里的项目仍是旧服装。以后从编辑器重新导出，需要先换 body 素材，或导出后再跑 `swap_body.py`。

## 最终版记录 (2026-12-22, 取代上一节的换装结论)

- mascot 最终版: `mascot-openrive.riv` (换装前原样), sha256 `2b4496b4249619378ee727d38ca7f6f766bcc23797735b7ac9c2a6533c2b967a`。`mascot-openrive.v6.riv` (牛仔版) 保留, 不再是最终版。
- mascot_blue 最终版: `mascot_blue-openrive.v8.riv`, sha256 `b6c82a5f187d87f887f54009af909b15ff986a9263dce7aa2e3bc7de1edf8929` (底版 v7)。v7 保留, 不再是最终版。
- v8 造型: 牛仔外套款式同 v7, 颜色改深蓝; 裤子改纯白简约款, 无缝线、口袋、腰头扣和卷边; 白色内搭、鞋、手、头和动画不变。
- 重建: `make_outfit.py . mascot_blue_navy` (配置项在 `outfit.config.json`, 图层在 `layers-navy/`), 再用 `swap_body.py` 从 v7 换入。
- 测试: `node scripts/outfit_test.js <rive.js> screenshots/navy mascot_blue_navy`; v7 与 v8 逐帧 2347 帧, 服装区外差异 0, 眨眼 10/10, 视线 9/9。
- OpenRive 编辑器项目仍是旧服装。

## 手势版 (2026-12-22, 当前最终版)

- mascot: `mascot-openrive.v8.riv` (底版 `mascot-openrive.riv`)，sha256 `f4f73d99a66b9b62de059ccc753d3a978eaa2ce8e88421e56ada3d9aa50d771b`，OpenRive 项目 `mascot-gestures-v8` (J5RE-07_Kbp1)
- mascot_blue: `mascot_blue-openrive.v10.riv` (底版 v8，服装保留)，sha256 `8cac1535c449b8814c89c8106e93b3cf5a475fa06b5b6cbb33f6e846461dd6a8`，项目 `mascot1-gestures-v10` (QBmbQeG9bApb)
- `mascot-openrive.v7.riv`、`mascot_blue-openrive.v9.riv` 是弃用的中间版 (手臂摆动时肩部露缝)，对应项目 `mascot-gestures`、`mascot1-gestures`；`mascot1g-spike` 是接口试验项目。
- 接口不变 (`blink` `talk` `talking` `lookX` `lookY`)。

### 手势 (参考视频时间点，秒)

| 名称 | 动作 | 参考帧 |
| --- | --- | --- |
| Wave | 举手挥手 | 11.5, 28.5 |
| Present | 单手向外摊开 | 39.5 |
| Shrug | 双手摊开 | 13.5 |
| Point | 侧向指 | 8.5, 95.5 |
| Victory | 比 V | 50.5 |
| Index | 竖食指 | 77.5 |

视频只用于读取动作特征，手臂和手全部自绘 (`layers-gesture/`)。

未做: 托下巴思考 (40.5 s)、手拢耳边、指向镜头、双手对指、持道具动作 (放大镜、硬币、纸张)。

### 行为

- `talking` 开: 每 2 秒换一个手势，用 Rive runtime 自带随机过渡 (状态 Random 标志)，下一个从另外 5 个里抽，不连续重复。
- `talking` 关: 2 帧内回到原静止画面。关后再开，首个手势可能与上次最后一个相同。
- `talk` (未开 `talking`): 一段嘴型加一个随机手势，然后回静止。
- 手势是姿势图层硬切换加肩部摆动，不是骨骼形变。上臂在躯干后、前臂和手在躯干前，摆动不露缝。
- `talk` 手势之间、`talk` 与随后的 `talking` 手势之间也可能重复。

### 重建

1. `imgvenv/bin/python -I scripts/make_gestures.py . mascot mascot_blue` (坐标 `scripts/gesture.config.json`)
2. `imgvenv/bin/python -I scripts/add_gestures.py . <mascot|mascot_blue> <底版.riv> <新.riv>`：直接写 .riv (读写器 `scripts/riv.py`，类型表 `riv_schema.json` 取自本机 OpenRive，MIT)。OpenRive MCP 不能导入图片和新建状态机层，所以没有走编辑器搭建；成品可导入编辑器，原样再导出逐字节一致。
3. `node scripts/gesture_test.js <rive.js 2.61.0> <输出目录> <底版.riv> <新.riv> <w> <h>` (mascot 588 900, mascot_blue 467 775)

### 测试 (官方 runtime 2.61.0，无头 Chrome)

两个角色: 无手势时与底版逐像素差 0 (含静止 20 s、自动张嘴)；眨眼 10/10；视线 9/9；`talk` 4/4 各一个手势；`talking` 40 s 出现 20 次、6 种、连续重复 0，脸部中心框 (x .32–.68, y .20–.50) 与底版差 mascot 0、mascot_blue 159 像素 (框角落扫到右肩外套，不在脸上)；手势中途关闭 5/5 两帧内复原；3 次重新加载序列各不相同。
截图 (画板原尺寸) 和录屏: `screenshots/gestures/`。只测了 web runtime 2.61.0。

已知不足: 自绘手臂比原袖子细，手比原手光滑；手势时躯干两侧为补画。

## 2026-12-22 关节手臂版 (mascot v9 / mascot_blue v11)

- 决定: 比 V 用独立 trigger `victory`，从讲话随机池移除。
- 手臂改为关节骨架，新增 托下巴 / 拢耳 / 指镜头 / 双手对指。
- 重建: `scripts/make_rig.py` (坐标 `scripts/rig.config.json`) → `scripts/add_rig.py` → `node scripts/rig_test.js <rive.js> <输出目录> <底版.riv> <新.riv> <w> <h>`。
- 成品、哈希、测试结果、已知差距见 `screenshots/rig/REPORT.md`。

## 手部重做与新手势 (mascot_blue v12 / v13)

- 底版 `mascot_blue-openrive.v8.riv`；只改了 mascot_blue，mascot 的成品未重建。
- v12: 手型改为带指节的 3D 手指骨架 (`scripts/make_rig.py`)；食指 0.91、无名指 0.94、小指 0.75 (中指为 1)；拇指从掌根低处长出。Camera 重做 (斜向前指，带指节和指甲)，Chin 改为托下巴手型。sha256 `865c5a80aafbb9ade414c91ea15866ac5733ee67b1c10820efd8f8173d9e16ef`。
- v13: 在 v12 上加 4 个手势，取自参考视频 `slefipmoreguestures.mp4` (秒): Explain (16, 98, 121)、Stop (70, 147)、Knock (33, 49, 127)、Hello (174)。原有 10 个手势保留。需要道具的 (放大镜、硬币、纸张) 未做。sha256 `6a582fc7a871ddd206896c0cdfdfcd8c034b73dd10c287e1d0853879e537db6c`。
- 与说话时间的绑定沿用原机制: `talking` 开着时每约 2.4 s 从 13 个手势里随机换一个 (不连续重复)，关掉即收回；`victory` 仍单独触发。
- `rig.config.json` 的 `extra` 列出后加的手势: 它们不参与袖子贴图长度的计算，原有袖子贴图逐字节不变。
- `make_rig.py` 由两个角色共用: 以后重建 mascot 会换成新手型。
- 测试: `node scripts/rig_test.js` 已支持 Windows (可用环境变量 `CHROME`)。对比图在 `screenshots/hands/`。
- OpenRive / Rive 编辑器里的项目未更新。

## mascot_blue v14 (当前版本)

- `mascot_blue-openrive.v14.riv`，sha256 `fbb30984e8d006c4b0467eb872caac9dfb8f79ac3da287e13d5034a7301f36f0`。v12、v13 保留。
- Chin: 改为食指弯钩轻抵下巴 (按参考视频 41 s)。
- 出界修正: Wave、Shrug、Hello、Present、Explain 的静止帧手指超出或贴画板边缘，现最少留 13 px。手抬起/收回的过渡瞬间仍会短暂出界 (v11 已有此现象)。
- Knock: 接拳的手向中间移。
- `rig.config.json` 的 `seg_len` 固定袖子贴图长度，移动姿势不再改变袖子贴图 (逐字节不变)。
- 测试 (runtime 2.61.0, 无头 Chrome): 眨眼 10/10，视线 9/9；讲话 150 s 63 次手势、13 种、无连续重复、无比 V；victory 触发正常；手势中途关闭后复原。无手势时与底版最大差 656 像素 (通道差 >24 的 188 像素)。
- v12–v14 未做 OpenRive 导入/再导出核对。
- 对比图: `screenshots/hands/after-v14.png`, `chin-shrug-v11-v14.png`。

## mascot_red v1 (2026-12-22)

- `mascot_red-openrive.v1.riv`: `mascot_blue-openrive.v14.riv` 只换外套图片，骨架、手、手势、动画和状态机逐字节不变。画板名仍是 `mascot`，接口与 mascot_blue 相同。
- 造型 (参考 `assets/mascot_red_*`): 红色皮夹克、翻领、拉链、斜插袋、红白条纹下摆和袖口、胸前白色 PORSCHE 字样、画面右袖上臂的盾形徽章 (取自参考照片)。白内搭和白裤子不变。
- 参考图里的小旗标 (缩小后像 É 的重音符)、另一袖的 911 字样、背面图案未做。
- 注意: PORSCHE 字样和徽章是他人商标，本仓库是公开的。
- 袖子: `swap_body.py` 只换 body 层，换不到袖子；`make_red.py` 同时替换 body、torso、rest、上臂、前臂和原手图层。
- 重建: `make_outfit.py . mascot_red` -> `make_gestures.py . mascot_red` -> `make_rig.py . mascot_red` -> `make_red.py . mascot_blue-openrive.v14.riv <新.riv>` (需要 Pillow >= 11.3 读 webp/avif)。
- 测试: `screenshots/mascot_red/` (test-result.json、all-gestures.png、blue-vs-red.png)。比对底版为只换了 body 的 v8。

- 完整运行时测试 (2.61.0): 眨眼 10/10，视线 9/9，静默时无手势，说话 150 秒 63 次手势、13 种、V 手势 0 次、相邻重复 0。

## mascot_red v2 (2026-12-23)

- `mascot_red-openrive.v2.riv`: 胸前字样 PORSCHE -> iTeaTime (仍以拉链分开: `iTea` | `Time`)；袖子盾形徽章换成 CYLTabBarController `Example` 的 AppIcon (裁成原盾形)。与 v1 相比非图片对象不变；图片变化在这两处，另有重建带来的少量零散像素 (每张几十个以内)。
- 改动: `scripts/racing.py`，新增 `assets/mascot_red_cyltabbar_appicon.png`。重建命令同 v1。`layers-red/` 里已提交的中间图层仍是 v1 的。

### mascot_red v2 补充 (2026-12-23)

- `layers-red/`、`layers-gesture/`、`layers-rig/` 下 `mascot_red` 的夹克图层已换成 v2 (临时副本重建的 `.riv` 与 v2 逐字节一致)。
- runtime 测试: `screenshots/mascot_red-v2/` (`rig_test.js`，old = v1，new = v2)。`screenshots/mascot_red/` 是 v1 的记录。
- 旧版标注: OpenRive 工程 `duo` (nMyUGqn4zxnz) 以及 `portrait-duo/private/duo.riv`、`duo.oriv` 是旧版 (PORSCHE 字样)，保留不改名不删除；定稿是工程 `duo.v2` (YmjJW8cKlmeD)。`mascot_red` 单独版不建 `.oriv`。
