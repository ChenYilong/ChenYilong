# PR 895, Mini Program: simulator steps MP1 to MP15 (24 Dec 2026)

Commit: `b98798d93df97c7ba882c56a86fcf191b82c6584`. The steps ran on the same Mini Program files before they were put on this commit (the folder
`CrossPlatform/wechat-miniprogram-cyltabbar/src` has the same tree).

Where: WeChat DevTools 2.02.0 on Windows, base library 3.18.1, simulated WeChat 8.0.5, iPhone 12/13 Pro 390 x 844. **No phone was used.** Own runs, not independent.

| Step | Result |
|:--|:--|
| MP1, MP2, MP3, MP6, MP7, MP8, MP9, MP10, MP13, MP15 | pass |
| MP4 screen reader | the attributes pass; what a reader says was not checked (no reader in DevTools) |
| MP5 native components | **fail for `canvas type="2d"`**: it is drawn over the sheet. The other seven components pass |
| MP11 long holds | pass, except two parts that could not be reached: "Restore order" with a hold of 340 to 499 ms, and the step buttons |
| MP12 two fingers, MP14 page scroll behind the sheet | not possible in the simulator, needs a phone |

- `README-steps.md`: what was done and seen in every step. The scripts named there are not published.
- `more-sheet-mp*.png`: pictures. `mp11-tries.jsonl`: every hold with its length and events. `mp2-readings.txt`, `mp4-aria.txt`, `bar-wxml.txt`: values read.
- The largest text size was set by replacing `wx.getAppBaseInfo` in the page, because the simulator always reports the standard size.
- Local paths are replaced by words in angle brackets. `raw-sha256.txt` has the sha256 of each original file, `SHA256SUMS.txt` that of the published files.
