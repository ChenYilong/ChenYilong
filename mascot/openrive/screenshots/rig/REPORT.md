# 关节手臂版: mascot v9 / mascot_blue v11 (2026-12-22)

## 成品
| 文件 | sha256 |
|---|---|
| `mascot-openrive.v9.riv` | `0f1987e8a2a97b69daf1ee2f05852874b2600101d52793593d6d8a86a531548c` |
| `mascot_blue-openrive.v11.riv` | `883b7db84779f5046b2af7e12eec6f019c37fee0e55ad8464cd4f476cc19f049` |

v8 / v10 未改。两个文件导入 OpenRive 后 diagnose valid，原样再导出逐字节一致。

## 比 V: 单独的数据绑定
- 属性名 `victory`，类型 trigger，在 view model `mascot Data` (画板 `mascot`，状态机 `State Machine 1`)。
- 只有它触发比 V；`talking` / `talk` 的随机池里已移除比 V。
- 静止时触发: 平滑抬手，保持约 2.4 s，回静止，不额外张嘴。
- 讲话中触发: 同样进出，之后回到随机讲话手势。
- 比 V 播放期间再次触发会被忽略 (按状态机结构推断，未单独测试)。

```js
const r = new rive.Rive({ src: 'mascot_blue-openrive.v11.riv', canvas, artboard: 'mascot',
  stateMachines: 'State Machine 1', autoplay: true, autoBind: true,
  onLoad: () => r.viewModelInstance.trigger('victory').trigger() });
```
(代码示例按 web runtime 接口写成；实测用的是同版本 runtime 的底层接口。)

## 本次改动
- 手臂改为肩、肘、腕关节骨架；袖子用原袖子贴图并加粗到原粗细。
- 手型按原手色阶重画；mascot_blue 托下巴用原左手，mascot 托下巴用原竖拇指手镜像。
- 手势间、进出静止都用 350 ms 缓动过渡；手型在过渡开始时直接切换，不做淡入淡出。
- 手势 10 个: Wave、Present、Shrug、Point、Victory、Index、Chin (托下巴)、Ear (拢耳)、Camera (指镜头)、Tap (双手对指)。持道具动作按要求不做。
- 随机用 runtime 自带的 Random 状态标志，9 个手势里抽，不连续重复。

## 官方 runtime 测试 (@rive-app/canvas-single 2.61.0, 无头 Chrome)
### mascot_blue v11 (通过)
- 眨眼 10/10，视线 9/9，四角透明。
- `talk` 12 次各一个手势，无比 V。
- `talking` 150 s: 63 次手势、9 种，比 V 0 次，连续重复 0。
- `victory` 静止时 3/3；讲话中 8 个不同时刻 8/8 (含过渡进行中)，当帧开始，保持 144–145 帧后回到随机手势。
- 比 V 中途关 `talking`: 播完后回静止。
- 过渡: 变化分布在 22–24 帧，单帧最多占 21%，没有硬切。
- 无手势时与底版最大差 621 像素 (通道差 >24 的 192 像素)，来自手臂拆层合成；不再是逐像素 0。

### mascot v9
**官方 runtime 测试没有跑完。** 本机负载平均值长期 500–1000 (非本任务的残留 `github-mcp-serve` 进程占大量 CPU，系统态占 70% 以上)，无头 Chrome 的动画帧停住，完整测试和快速测试 (只截 10 个手势和一次讲话序列) 各试了两次，都卡在加载后的第一阶段，没有出结果。
已有的证据: 与 mascot_blue 同一套脚本和同一个构建流程，只是坐标和贴图不同；v9 导入 OpenRive 后 diagnose valid，再导出逐字节一致；离线预览 (`layers-rig/mascot/preview.png`) 10 个手势都正常。`victory` 触发、随机池、过渡参数的实际运行结果只有 mascot_blue 的实测。
机器安静后重跑: `node scripts/rig_test.js /Volumes/MacData/Caches/claude-501/rivtest/rive.js <输出目录> mascot-openrive.riv mascot-openrive.v9.riv 588 900` (加环境变量 `QUICK=1` 只截图)。

录屏和截图在本目录。

## 仍有差距
- 自绘手比原手光滑，细节少。
- 抬臂时肘部是两段圆管相接，没有衣褶形变；躯干两侧为补画。
- 只测了 web runtime 2.61.0。
