---
title: mascot OpenRive 工程文件与恢复步骤
date: 2026-12-22
tags: [mascot, rive, openrive]
source: https://github.com/UpstandPlatform/OpenRive/blob/v0.2.14/docs/source-format.md
---

# mascot OpenRive 工程

`projects/*.oriv` 是 OpenRive 官方的可编辑工程备份格式 (ZIP: `openrive.json` + 图片素材)，从 Mac 版 0.2.14 的数据副本导出。版本历史见 `NOTES.md`。

## Windows 恢复步骤

1. `git pull`。
2. 安装 OpenRive 0.2.14: [Release 页面](https://github.com/UpstandPlatform/OpenRive/releases/tag/v0.2.14) 下载 `win-x64-OpenRive-Setup.zip`，解压后运行安装程序。
3. 打开 OpenRive，在文件列表页点 Import，或把 `.oriv` 拖进窗口 (可多选)。工程名取自文件名。
4. 打开工程即可编辑；导出运行时文件用 `Ctrl E`。

只需要最新版时，导入 `mascot1-v11-final.oriv` 和 `mascot-v9-final.oriv` 两个即可。

注意: `.oriv` 文件名仍是改名前的 `mascot1`，即现在的 `mascot_blue`。更新的 `mascot_blue-openrive.v14.riv` 和 `mascot_red-openrive.v1.riv` 没有对应的 `.oriv`，需要时直接导入 `.riv`。

## 文件对照

| 工程文件 | 对应的 `.riv` | 说明 |
| --- | --- | --- |
| `mascot1-v11-final.oriv` | `mascot_blue-openrive.v11.riv` | mascot1 最新版 (关节手臂 + 比 V)；Mac 上名为 Untitled |
| `mascot-v9-final.oriv` | `mascot-openrive.v9.riv` | mascot 最新版；Mac 上名为 Untitled；完整 runtime 测试未跑完 |
| `mascot1-gestures-v10.oriv` | `mascot_blue-openrive.v10.riv` | 手势版 |
| `mascot-gestures-v8.oriv` | `mascot-openrive.v8.riv` | 手势版 |
| `mascot1-gestures.oriv` | `mascot_blue-openrive.v9.riv` | 弃用 (肩部露缝) |
| `mascot-gestures.oriv` | `mascot-openrive.v7.riv` | 弃用 (肩部露缝) |
| `mascot1g-spike.oriv` | 无 | 接口试验 |
| `mascot1e.oriv` | `mascot_blue-openrive.v6.riv` | 旧版 |
| `mascot1d.oriv` | `mascot_blue-openrive.v5.riv` | 旧版 |
| `mascot1c.oriv` | `mascot_blue-openrive.v4.riv` | 旧版 |
| `mascot1b.oriv` | `mascot_blue-openrive.v3.riv` | 旧版 |
| `mascot1.oriv` | 无 | 导出后被改过的早期工程 |
| `mascot.oriv` | `mascot-openrive.v5-project-check.riv` | 旧版 |
| `mascot-figurine.oriv` | 无完全一致的文件 | 手办版 |

## 导出后保留与丢失

- 保留: 画板、图层、时间线、状态机、监听器、view model、内嵌图片。14 个工程都重新导入过空数据库，再导出的 `.riv` 与原工程逐字节一致 (用 0.2.14 CLI 测试，未在 Windows 上测试)。
- 丢失: 项目 ID (脚本里写死的 ID 要换)、所有者、创建/修改时间、缩略图、分享设置、撤销历史。
