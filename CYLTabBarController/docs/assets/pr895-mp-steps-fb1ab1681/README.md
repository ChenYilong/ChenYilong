# Mini Program simulator records, commit fb1ab1681

These are simulator records. No build and no device was used. The results by row and step are in [report.md](report.md).

## Environment (every record in this folder)

| Item | Value |
|:---|:---|
| Commit | fb1ab1681 |
| DevTools | Stable 2.02.2612020 |
| Base library | 3.18.1 (project setting `latest`) |
| Simulated WeChat | 8.0.5 |
| Simulated device | iPhone 12/13 (Pro), 390 x 844 (window 390 x 753), iOS 10.0.1 reported, text size 16; light unless a record says dark. The simulator was switched back to iPhone 17 after the runs. |
| Host OS | Windows 11 Pro 10.0.22631 |

| Run | Time (NZDT, 28 Dec 2026) | C: free before, bytes | C: free after, bytes |
|:---|:---|:---|:---|
| Hold window on "Restore order" | 06:36 to 06:52 | 11,309,346,816 | 9,950,560,256 |
| Status rows, canvas, dark and right to left | 06:57 to 07:48 | 9,950,658,560 | 11,350,417,408 |

Times in the `.jsonl` files are UTC.

## Method

A copy of the example was used, with the library folders for the bar, the sheet and the card identical to `src` at the commit.
`patch.js` and then `patch2.js` add probe handlers and options to the copy (7 tabs with the plus button unless a check says
otherwise), and `patch.js` makes the page of native components from `nc-page/` (copied into the example first). `lib.js` sends
real coordinate touches. `patch.js` adds a host `bind:longpress` to the bar; it is on only for the hold window.

| File | Content |
|:---|:---|
| `mp11.js`, `mp11-attempts.jsonl` | the hold window on "Restore order" |
| `status.js`, `status.jsonl` | the status rows: layout, "More", card |
| `disabled.js`, `disabled-row.jsonl` | the disabled-row check repeated |
| `mp5.js`, `mp5.jsonl` | native components under the sheet |
| `darkrtl.js`, `dark-rtl.jsonl` | the card in dark mode and right to left |
| `shots/` | screenshots of the simulator |

## Hold window on "Restore order" (MP11)

Before each hold a row was dragged so that "Restore order" showed. The hold time is the `timeStamp` of `touchend` minus that of
`touchstart`; the time after `reorder` in the `events` field uses another clock. The run stopped at 28 of at most 60 attempts
because free space on C: fell below 10 GB. Only "Restore order" was run.

In all 5 holds inside the design window of 340 to 499 ms (attempts 10, 12, 13, 16 and 25: 360, 409, 465, 426 and 441 ms) the
host long press fired, no tap followed, and the order was restored.

- Attempt 23 has no result: the lift never reached the page.
- Attempt 24: a hold of 1176 ms restored the order, but no host long press was recorded. Not explained.
- Attempts 7 and 28 (258 and 39 ms) were plain taps and restored the order. The other 19 holds were 500 ms or longer and restored it.

## Notes on the status checks

- The first pass of the default card checks read the marks of the "More" card from the wrong data and reported one failure. The
  reader was corrected and all default card checks were run again; `status.jsonl` holds the second run.
- One check in `status.jsonl` failed: "a disabled row does nothing" for `system`. That record shows that neither row was disabled,
  so the check did not test a disabled row. Run alone, it passed 3 of 3 for `system` and 3 of 3 for `default`
  (`disabled-row.jsonl`). Why the first try had no disabled row is not explained.
