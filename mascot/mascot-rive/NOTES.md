> 已弃用。当前交付物见 [figurine-riv/NOTES.md](../figurine-riv/NOTES.md)。

---
title: Rive 吉祥物工程说明
date: 2026-12-21
tags: [rive, mascot]
---

原创扁平矢量角色，按本人照片的特征手写 (照片未放入工程)。没有引用 assets/ 里的任何图片。

- 源文件: `scene.rml`。画板 `Mascot` 500x660，状态机 `MascotMachine`
- View Model `Mascot`: 触发器 `blink`、`cheer`
- 交互: 指针移动眼球跟随；点击角色欢呼；随机间隔眨眼 (约 1.4 / 2.8 / 4.4 秒)
- 预览: 在本目录运行 `rive .`

## 导出 .riv (需要登录)

在 `mascot/` 目录运行:

    rive login && rive mascot-rive --publish

产物: `mascot-rive/build/mascot-rive.riv`

## 2026-12-21 改用手办版吉祥物

本节覆盖上文。本工程不再是弃用状态；上面“扁平矢量角色”的描述是旧版本，备份在 `build/scene.v2-vector.rml.bak`。

- 素材：`assets/`。`body`、`brows`、`mouth_rest/half/open` 从 `../figurine-riv/mascot-figurine.riv` 提取；`thumb` 从 `body` 裁出。眼睛是 `scene.rml` 里的矢量图形。
- 画板 `Mascot` 1176×1880（原 500×660），无背景色。状态机仍是 `MascotMachine`。
- View model `Mascot`：trigger `blink`、`cheer`、`talk`；boolean `talking`。
- 原有效果：待机浮动、随机眨眼、点击欢呼（跳两下、拇指手放大、闪光、张嘴、眉毛上移）。
- 视线跟随：只有眼内高光跟随指针，眼球不动。
- 新增：自动说话、`talk`、`talking`，张嘴时眉毛上移。
- 与原版差异：手臂是位图的一部分，欢呼时不再抬臂，改为拇指手放大；地面阴影和背景色已去掉。
- 没有 `lookX`、`lookY`（`figurine-riv` 版本有）；本工程用指针直接驱动。

检查：`rive . --verify`、`rive inspect . --summary`、`rive . --commands < build/check.cmds`（截图在 `build/v3/`）。预览：`rive .`。

导出 `.riv` 需要登录：在 `mascot/` 下运行 `rive login && rive mascot-rive --publish`。`build/` 在 `.gitignore` 里，不会随 git 提交。
