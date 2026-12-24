---
title: portrait-duo (人像 + 两个 mascot)
date: 2026-12-22
tags: [mascot, rive, openrive]
---

# portrait-duo

人像两侧肩上各一个 mascot: 左 `mascot_red` (手托脸发呆，另一只手扒住肩头，整体左倾 30°)，右 `mascot_blue` (双手扒着肩线探头看，右倾 30°)。袖子用各自源 `.riv` 里的袖子贴图 (同样的材质、袖口和缝线)；托脸的手按草图描出轮廓；另外三只手扒在肩头前面，四指加拇指 (四指等距平行，小指细一半、在最外侧；红色的手指与手臂平行)，指尖贴着衣服，整只手到指尖同一套光照，没有深色指尖和接触阴影。手都用 mascot 自己的肤色做立体明暗，不描边；草图的第三方角色本身没有使用。

**人像照片不进 git。** 所有含照片的文件都在 `private/` (该目录的 `.gitignore` 是 `*`)。本仓库是公开的。

## 怎么触发讲话

画板 `duo`，状态机 `State Machine 1`。每个 mascot 有独立的 view model 实例 `mascot_red` / `mascot_blue`:

```js
const vm = riv.viewModelInstance;               // @rive-app/canvas-single, autoBind: true
const red = vm.viewModel('mascot_red');
red.boolean('talking').value = true;            // 持续张嘴讲话, false 停止
red.trigger('talk').trigger();                  // 说一句
vm.viewModel('mascot_blue').boolean('talking').value = true;
```

其他沿用原接口: `blink` (trigger)、`lookX` / `lookY` (-1/0/1)。

- 静止时也有原文件自带的眨眼和间歇性嘴部动作。
- 手臂是一张固定的图层: 讲话只动嘴和眉毛。原文件的随机讲话手势和 `victory` 触发后看不到变化。

## 构建和测试

需要: 带 OpenCV 的 Python、Chrome、`@rive-app/canvas-single@2.61.0` 的 `rive.js`，人像放在 `private/avatarwithoutmascot.jpeg`。

```sh
python -I build.py private/avatarwithoutmascot.jpeg private/duo.riv   # 不覆盖已有文件
node test.js <rive.js> private/duo.riv private/test
```

| 文件 | 作用 |
| --- | --- |
| `layout.json` | 位置、倾角、缩放、裁切线、肩线遮挡参数 |
| `build.py` | 合成 `.riv`；源文件 `mascot_red` v1、`mascot_blue` v14 只读 |
| `arms.py` | 手臂 (源贴图) 和手 (托脸手、抓肩手) |
| `test.js`, `chrome.js`, `shot.js` | 官方 runtime 测试和截图 |

`layout.json` 的肩线参数按这张照片调过；换照片要重调。

## 2026-12-23: 红色外套改版

`layout.json` 和 `arms.py` 现在指向 `mascot_red` v2 (iTeaTime 字样 + CYLTabBarController 图标)。产物: `private/duo.v2.riv`、`private/preview-{square,full}-v2.png`、`private/test-v2/`；上一版文件保留。`duo.oriv` 仍是上一版。

## 2026-12-23: 编辑器工程补齐 v2

- `private/duo.v2.oriv`: 从 `duo.v2.riv` 导入 OpenRive 工程 `duo.v2` (YmjJW8cKlmeD) 后导出；从该工程再导出的 `.riv` 与 `duo.v2.riv` 逐字节一致。`duo.v2.riv` 没有改动。
- `private/duo.riv`、`private/duo.oriv`、OpenRive 工程 `duo` (nMyUGqn4zxnz) 仍是旧版 (PORSCHE)。
- 预览: `private/test-v2b/preview.{png,gif,mp4}`。
