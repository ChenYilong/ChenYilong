# Results, commit fb1ab1681, simulator only (unverified on a device)

## Status rows

| Row | Layout | "More" | Card |
|:---|:---|:---|:---|
| `miniprogram/default` | pass | pass | pass |
| `miniprogram/system` | pass | pass | pass (the disabled-row check failed once without a disabled row, then passed 3 of 3) |
| `miniprogram/flatDesign` | pass | pass | pass |
| `miniprogram/liquidGlass` | pass | pass | pass |

- Layout: 1 to 8 tabs, and 4 and 7 tabs right to left. Slot order and folding as the rules give, equal slot widths, the plus
  button centred for 2 tabs or more (design value: 195 of 390).
- "More": a tap opens the sheet and selects nothing; "More" looks selected while it is open and while a folded tab is selected;
  a dot while a folded tab has a badge; no "More" and no sheet with symmetry false or without a plus button.
- Card: a long press on three tabs and on the plus button shows their rows and selects nothing; a chosen row reports
  `longpressitem`; a tab without rows shows no card; a disabled row does nothing; a long press on "More" shows the folded tabs
  with the check mark and the dot.

## Tab card, Mini Program row

| Part | Result |
|:---|:---|
| Long press card with static rows (D3, D4) | pass. The order of callbacks and card (D3) was not checked. |
| No rows (D2) | pass for a tab without rows |
| Close paths (D8) | pass: tap outside, a tap on a tab of the bar, the plus button, a row, a reload of the tabs. Rotation, background and escape: not run. |
| Dark mode (D9) | pass, by screenshot |
| Right to left (D10) | pass: content mirrored, the dot at the left inside the card |
| Long press on "More" (D13) | pass for the single Mini Program case. The 340 to 499 ms hold on "More" was not run. |
| Disabled row (D15) | pass for the row; keyboard: not run (the Mini Program card has no keyboard handling) |
| Tap on "More" opens the sheet | pass |
| Geometry (part of D1) | measured: width 300, side margin 20, gap 10 above the tab, row pitch 63.3. The plus button's card is centred on it, 35 above the slot top (the raised button reaches above the slot). The full D1 comparison: not run. |
| D12, D17, D18 | not run |
| Light colors (D16) | not run |
| D19, D20 | not run: they need a phone and a screen reader |

## Steps of the More sheet

| Step | Result |
|:---|:---|
| MP5, native components under the sheet | **fail**: the `type="2d"` canvas is drawn over the sheet at both heights, also with `z-index: -1`. No component received any of the taps. The other seven components were under the sheet in the screenshots. |
| MP11, hold window on "Restore order" | pass: 5 of 5 holds in the window; see [README.md](README.md) for attempts 23 and 24. The other controls of MP11 were not run again. |
