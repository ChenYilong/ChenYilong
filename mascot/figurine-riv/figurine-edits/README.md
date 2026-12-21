---
title: 手办图层脚本说明
date: 2026-12-21
tags: [rive, mascot, scripts]
---

这些脚本保留给其他项目复用。需要 python3、numpy、opencv。

| 脚本 | 用途 | 用法 |
| --- | --- | --- |
| `retouch.py` | 第一遍修图，输出图层 | `python -I retouch.py <assets_dir> <out_dir>` |
| `compose.py` | 抠图、抬手、嘴部三帧 | `python -I compose.py <assets_dir> <out_dir> <out2_dir>` |
| `rive_upload.py` | 图片传入本机 Rive 编辑器 | `python3 -I rive_upload.py <图片绝对路径> <资源名> …` |
| `rive_export.py` | 从编辑器导出 `.riv`（不覆盖已有文件） | `python3 -I rive_export.py <输出.riv> <参考图>` |

注意：

- `retouch.py`、`compose.py` 读取 `mascot1.jpg`、`mascot2.jpg`。当前 `assets/` 里是 `.png`，直接运行会失败，需要先改文件名或脚本。
- 两个脚本里的坐标是按这两张原图手工标定的，换图要重新标定。
- 上传和导出需要本机 Rive 编辑器开着目标文件。
