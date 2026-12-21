---
title: 手办版吉祥物 mascot-figurine.riv
date: 2026-12-21
tags: [rive, mascot]
source: ../README.md
---

# mascot-figurine.riv

> **清理说明（2026-12-21）：** 只保留最终版 `mascot-figurine.riv`（sha256 `b4761b58424b9c28ac5c5951a0e1fc7771f55b2cf8f11957a7ef11e307720f8d`）。下文提到的其他版本、备份、`figurine-edits/`、`mascot-rive/`、`screenshots/v11/`、`load-900ms.png` 已移到废纸篓（该磁盘的 `.Trashes`，可恢复）。下文的图层生成、上传、导出命令需要先恢复 `figurine-edits/` 才能运行。

当前交付物。历次备份和已弃用的扁平矢量版已移到废纸篓。

## 运行时接口

- Artboard：`mascot`（1176×1800）
- State machine：`State Machine 1`，开启 `autoBind`
- View model `Mascot`：trigger `blink`、`cheer`；number `lookX`、`lookY`
- 随机眨眼、指针视线跟随、点击欢呼

## 图层

`../figurine-edits/out/` 中的 `base.jpg`（底图）、`brows.png`（眉毛）、`mouth.png`（嘴）。眉毛和嘴可单独替换。原图 `../assets/` 未改动。

重新生成图层（在 `mascot/` 下，需要 numpy 和 opencv）：

    python -I figurine-edits/retouch.py assets figurine-edits/out

图层经本机 Rive 编辑器 MCP 导入和导出（编辑器需开着该文件）：

    python3 -I figurine-edits/rive_upload.py <图层文件绝对路径> <资源名>
    python3 -I figurine-edits/rive_export.py <输出.riv 绝对路径> assets/mascot2.jpg

上传后把 Image 对象指向新资源，并设置资源的 includeInExport。编辑器文件：https://editor.rive.app/file/a-mascot-character-that-blinks/2812716

## 修图内容

- 眉毛：取原图整条眉毛的轮廓（含眉尾），抹平成光滑胶质材质；右眉是左眉的镜像
- 嘴：去掉贴图色块和带 Canva 水印的剪贴画，按原笑形重画
- 衣服：补全门襟、纽扣、皮带扣
- 手：画面右手换成 `mascot1.jpg` 的竖大拇指

## 已知限制

- 只导出了白衬衫这一个 artboard；另一个（`mascot1.jpg`）留在编辑器文件里
- 大拇指手直接盖在袖口上，放大看衔接不自然
- 眼珠偏移时眼眶边缘有一圈很淡的遮盖痕迹
- `.rev` 备份导出被工作区套餐拒绝；rive CLI 未登录
- 原图是 Funko 风格手办形象，公开或商用有侵权风险

## 2026-12-21 第二轮（抠图、说话动画、抬手）

当前 `mascot-figurine.riv` sha256 `d7eec7d4…`。以上各节中与本节冲突的内容以本节为准。

运行时接口新增：trigger `talk`（说一句，约 1.6 秒）、boolean `talking`（持续说话）。不输入时嘴每隔 2.5–5 秒自动说一句；眨眼、视线、点击欢呼不变。

| 要求 | 状态 |
| --- | --- |
| 1 抠图去背景 | 完成：角色层透明，画板底色已删 |
| 2 正面微笑 | 用户撤销：嘴恢复为原卡通侧笑样式 |
| 3 讲话动画 | 完成：静止/半开/张开三帧，同一卡通画风 |
| 4 鼻下到嘴上抹平 | 完成：去掉鼻底的白丝和黑点 |
| 5 缩短鼻嘴间距 | 用户撤销：嘴保持原位置 |
| 6 拇指手更高更大 | 完成：顶端 y 1095 对 1270，面积 29708 对 15538 像素 |

生成顺序（在 `mascot/` 下）：

    python -I figurine-edits/retouch.py assets figurine-edits/out
    python -I figurine-edits/compose.py assets figurine-edits/out figurine-edits/out2

静帧与测试结果在 `screenshots/`：`still.png`、`talking-open-mouth.png`、`test-result.json`。

限制：
- 当前套餐导出的 `.riv` 开头约 2 秒显示黑底 `RIVE` 启动画面，之后背景才透明；去掉需要付费套餐
- 抬起的手臂取自 `mascot1.jpg` 并改成衬衫色；放大看肩部接缝和袖口颜色略有差异
- 改动前备份：`figurine-riv/mascot-figurine.v7-before-talk.riv`（之后的 `v8`–`v10` 是嘴型迭代）、`figurine-edits/v6-backup/`（已移到废纸篓）

## 2026-12-21 第三轮：衬衫、皮带、动画精简

本节覆盖上文中关于皮带、欢呼、身体浮动、闪光、`cheer` 的描述。

- 衬衫：躯干、两只袖子、门襟、口袋、纽扣、袖口改为同一材质；领口重画为平滑翻领。
- 皮带：已取消，腰部直接接长裤。
- 动画：只保留眼睛（眨眼、视线跟随）和嘴（说话）。身体浮动、点击欢呼、闪光已删除。
- 接口（view model `Mascot`）：`talk`、`talking`、`blink`、`lookX`、`lookY`。`cheer` 已删除，调用方需移除相关代码。
- 文件：`mascot-figurine.riv`，sha256 `b49295c39f5028623054cd031b60ff7db83900c897aa8d460b35b074a2ab4bd1`，1126377 字节。
- 改前备份：`mascot-figurine.v11-before-shirt.riv`、`mascot-figurine.v12-old-shirt.riv`（两者内容相同，sha256 `d7eec7d4…`）；`../figurine-edits/v11-backup/`；旧截图在 `screenshots/v11/`。（已移到废纸篓）
- 浏览器测试：四角透明；`talk`、`talking` 生效，关闭后嘴停止；12 秒内眨眼 4 次。视线跟随本轮未在浏览器复测，编辑器模拟中 `lookX` 状态切换正常。

## 2026-12-21 第四轮：撤销衬衫与皮带改动

本节覆盖第三轮的衬衫、领口、袖子、皮带描述。动画精简（只保留眼睛和嘴）不变。

- 身体图层恢复为第三轮之前的版本（素材 `mascot-body-v8`），`compose.py` 恢复为 `v11-backup/` 中的版本。
- 文件：`mascot-figurine.riv`，sha256 `b4761b58424b9c28ac5c5951a0e1fc7771f55b2cf8f11957a7ef11e307720f8d`，1145777 字节。
- 被撤销的统一材质版本：`mascot-figurine.v13-uniform-shirt.riv`、`../figurine-edits/v12-shirt-backup/`。（已移到废纸篓）
- 浏览器测试：四角透明；`talking` 嘴部切换正常；视线四个方向均有变化；`cheer` 已不存在。

## 2026-12-21 第五轮：眉毛随嘴部开合

- 张嘴时眉毛上移 16 px（画板 1176×1800），闭嘴时回到原位；自动说话、`talk`、`talking` 都同步。接口不变。
- 文件：`mascot-figurine.riv`，sha256 `3e19000c0484d7616384fe64ffa1377bf974887bb8411e3743b3c23d5bede45a`，1146067 字节。上文的旧 sha256 已过期。
- 浏览器测试（588×900）：闭嘴时眉毛在 y=217，张嘴时 y=209；视线四向有变化；9 秒内眨眼 3 次；四角透明。
- 改前备份已移到废纸篓。

## 2026-12-21 第六轮：视线改为高光跟随

- 眼球固定不动，只有眼内白色高光跟随指针（`lookX`、`lookY`）。接口不变。本节覆盖上文“眼珠偏移”的描述。
- 高光静止位置向眼球中心移了约 10 px（画板坐标），保证四角极限位置仍在眼球内。
- 文件：`mascot-figurine.riv`，sha256 `525100c08010e8a83713b4d059a267fbfe388e69c10e73f742d7b732090a4295`，1146087 字节。上文的旧 sha256 已过期。
- 浏览器测试：指针左右上下时 `lookX`、`lookY` 正确变化，高光方向一致；眨眼、说话正常。
- 要求适用于所有 `.riv`，`mascot1-figurine` 制作时同样处理。

## 2026-12-21 版本保留规则

旧版本和脚本不再删除。脚本在 `figurine-edits/`。之前移到废纸篓的旧 `.riv` 需要在访达里“放回原处”。

更正：脚本现在位于 `figurine-riv/figurine-edits/`，不在废纸篓。上文 `../figurine-edits/` 路径按此理解。

## 2026-12-21 第七轮：云端只保留核心画板

- 云端 2812716 删除画板 `1-46`（`Snipaste_2026-12-21_17-13-14`，旧 `mascot1` 版本），只保留 `1-33`。
- 重新导出 `mascot-figurine.riv`，sha256 `525100c08010e8a83713b4d059a267fbfe388e69c10e73f742d7b732090a4295`。
- `.riv` 里的 `Watermark`、`NuRiveBrandmark01`、`NuRiveWordmark01` 由免费套餐导出时注入，未改动二进制。
- 备份保留：`mascot-figurine.v14-before-artboard-delete.riv`、`mascot-figurine.v15-pre-export.riv`（内容相同）。

套餐升级后复查：重新导出（`mascot-figurine.v16-after-upgrade-check.riv`）与当前文件完全相同，仍含三个水印画板和启动画面。截图 `screenshots/load-400ms-after-upgrade.png`。

## 2026-12-21 第八轮：眼球颜色与头发一致

- 眼球渐变改用头发像素取样值：高光 `#5E4E4E`、主色 `#3D2B25`、阴影 `#2A1B13`。白色高光和跟随方式不变。
- 文件：`mascot-figurine.riv`，sha256 `811c244b5de995a2a0f4c27a7c9f43384da728efaa3c47c22254c806bf648f81`。
- 备份：`mascot-figurine.v17-before-eye-colour.riv`。
- 截图：`screenshots/eyes-before-after.png`（左改前，右改后）。

## 2026-12-21 第九轮：眼球和眉毛改为黑色

本节覆盖第八轮（眼球与头发同色已撤销）。

- 眼球渐变：高光 `#54565C`、主色 `#1D1E22`、边缘 `#0A0A0C`。白色高光不变。
- 眉毛：新图层 `figurine-edits/out2/brows_black.png`（资源 `mascot-brows-black`），高光 `#292B2F`、主色 `#1C1D1F`、阴影 `#111213`。
- 文件：`mascot-figurine.riv`，sha256 `ea15029a77f49b47c8fc126d9531b1d0600927506f141a84c4ed9641e0e456e6`。
- 备份：`mascot-figurine.v18-before-black.riv`。
- 浏览器测试：9 秒眨眼 3 次；`talk`、`talking` 正常；张嘴时眉毛上移（y 216 → 208），停止后回到 216。
- 截图：`screenshots/black-before-after.png`、`talking-open-black.png`。

## 2026-12-21 第十轮：头发、眉毛、眼球统一黑色

- 三者同一组色值：高光 `#54565C`、主色 `#1D1E22`、阴影 `#0A0A0C`。发丝纹理明暗和眼球白色高光保留。
- 新图层：`figurine-edits/out2/body_black_hair.png`（资源 `mascot-body-black-hair`）、`out2/brows_black_v2.png`（资源 `mascot-brows-black-v2`）。
- 文件：`mascot-figurine.riv`，sha256 `11034f6ec9823c24ed5bb0467d049f73b2a6c0bdf6509807437913d1fd7a6a87`。
- 备份：`mascot-figurine.v19-before-black-hair.riv`。
- 浏览器测试：9 秒眨眼 4 次；`talk`、`talking` 正常；眉毛张嘴 y 209、闭嘴 217。
- 截图：`screenshots/black-hair-before-after.png`、`talking-open-black-hair.png`。
- 导出脚本报告的 “JPEG: 1” 是 PNG 压缩数据里的巧合字节，实际内嵌 5 张 PNG。

## 2026-12-21 第十一轮：核心画板改名为 mascot

- 云端 2812716 画板 `1-33` 改名为 `mascot`。加载时画板名用 `mascot`。
- 文件：`mascot-figurine.riv`，sha256 `8c8b4dba7b9a4debc5be4d5010f23ce795f5bcc933cc3eaeab112b16afab208f`。
- 备份：`mascot-figurine.v20-before-rename.riv`、`README.before-rename.md`。
- `../README.md` 里 4 处旧画板名已改为 `mascot`。
- 测试：9 秒眨眼 2 次，`talk`、`talking` 正常。
