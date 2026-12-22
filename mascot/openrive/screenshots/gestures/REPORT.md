手势版已完成并通过官方 runtime 测试。

交付 (目录 /Volumes/obsidian/chenyilong/chenyilong/ChenYilong/mascot/openrive):
- mascot-openrive.v8.riv  sha256 f4f73d99a66b9b62de059ccc753d3a978eaa2ce8e88421e56ada3d9aa50d771b
- mascot_blue-openrive.v10.riv  sha256 8cac1535c449b8814c89c8106e93b3cf5a475fa06b5b6cbb33f6e846461dd6a8 (v8 深蓝外套白裤保留)
- 原尺寸截图和录屏: screenshots/gestures/ (mascot-contact.png, mascot_blue-contact.png, *-talking.mp4, *-result.json); 说明在 NOTES.md

实现方式 (请先看): 两个 .riv 是用脚本 scripts/riv.py 直接写二进制生成的，不是在编辑器里搭建 (MCP 无法导入图片和新建状态机层; OpenRive skill 不建议直接改序列化文档)。成品已导入编辑器项目 mascot-gestures-v8 / mascot1-gestures-v10，诊断 valid，原样再导出逐字节一致。

手势 6 种 (视频秒数): 举手挥手 11.5/28.5; 单手摊开 39.5; 双手摊开 13.5; 侧向指 8.5/95.5; 比V 50.5; 竖食指 77.5。

行为: talking 开则每 2 秒按 Rive runtime 随机过渡换手势，不连续重复; 关则 2 帧内回静止; talk 触发一段嘴型加一个手势。接口名不变。

测试 (web runtime 2.61.0, 无头 Chrome, 两角色): 无手势时与底版逐像素差 0; 眨眼 10/10; 视线 9/9; talk 4/4; talking 40s 出现 20 次、6 种、连续重复 0; 中途关闭 5/5 复原; 3 次重载序列不同; 脸部中心框差异 mascot 0、mascot_blue 159 像素 (右肩外套，不在脸上)。

做不到 / 不足:
- 未做托下巴、拢耳、指镜头、双手对指、持道具动作。
- 自绘手臂比原袖子细，手比原手光滑; 手势时躯干两侧是补画的。
- 手势是姿势硬切换加肩部摆动，不是连续形变。
- 关后再开、连续 talk、talk 接 talking 时，首个手势可能与上一个相同。
- 文件约 2.3MB (原 1.0-1.1MB); 未测原生端 runtime。
- v7/v9 是本次弃用的中间版 (肩部露缝)，保留在目录里; OpenRive 里另有 mascot-gestures、mascot1-gestures、mascot1g-spike 可删。
未 commit / push，未外传素材。
