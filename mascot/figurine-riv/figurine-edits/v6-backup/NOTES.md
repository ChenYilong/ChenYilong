---
title: 手办版吉祥物 mascot-figurine.riv
date: 2026-12-21
tags: [rive, mascot]
source: ../README.md
---

# mascot-figurine.riv

当前交付物。`mascot-figurine.v1-*.riv` 到 `v6-*.riv` 是历次备份（`v1` 内嵌未修的原图）。`../mascot-rive/` 是已弃用的扁平矢量版。

## 运行时接口

- Artboard：`Snipaste_2026-12-21_17-16-17`（1176×1800）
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
