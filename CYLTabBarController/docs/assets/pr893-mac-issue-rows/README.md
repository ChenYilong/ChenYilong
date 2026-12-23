# PR 893: Mac worker originals behind issue rows 55, 56, 60, 61, 62 and docs/Merge-To-Master.md:320-321

Rebuilt 23 Dec 2026 from the worktrees hm-mac-run and hm-mac-rtl (read only). Own runs, not independent. Published 23 Dec 2026.
All runs: macOS 27.3 arm64 host, arm64-v8a HarmonyOS emulator (OpenHarmony 6.0.1.112, API 21, 1316x2832), DevEco Studio 6.0.1.
Text files: paths, host names, user name and e-mail addresses replaced by <REPO>, <VAULT>, <CACHE>, <HOME>, <HOST>, <USER>, <EMAIL>.
Then checked with redact.py (rebuilt after the restart; it removes earlier review text), which changed nothing. Images are copied unchanged.
SHA256SUMS covers every other file. MANIFEST.txt lists the originals' sha256; scrubbed text files no longer match those.

| Folder | Row | Commit | Date | What |
|:---|:---|:---|:---|:---|
| row55/step2 | 55 | 9807977fd (patched builds: exp2, exp3); step2/master: 887d98aaf | 20 Dec | driver.out per series, faultlogs, six sample screenshots |
| row55/diffs | 55 | 9807977fd, 887d98aaf | 20 Dec | patches, build logs, the app's own counter lines (excerpt) |
| row55/step3-exp3 | 55 | patched 9807977fd | 20 Dec | ohosTest and unit-test logs |
| row55/stepA | 55 | not recorded in the folder (by time: faultlogs on the unpatched build, lgExp2 on the exp2 patch) | 20 Dec | Liquid Glass faultlogs with the cylGlassMoveLens chain; the 8 taps with the patch |
| row56/step5 | 56 | 9807977fd | 20 Dec | gallery screenshots, light and dark, before any fix |
| row60/step4 | 60 | 9807977fd with the 4-line patch of row 55 (three lines added, one changed) | 20 Dec | D1 and D4 screenshots, sequences log |
| rows61-62-merge/rtl | 61, 62, Merge-To-Master | base 9807977fd, fix 6d78a3c8c | 20-21 Dec | results, bounds, ohosTest, node tests, codelinter, build logs, 8 screenshots |

Recounted from these files:
- Row 55: 9807977fd not responding after 25 s: City 9 of 10, Message 9 of 10, Me 10 of 10, idle 0 of 5; master 9 of 12 (the 3 idle runs responded); exp2 and exp3 0 of 20 each.
- Row 61: base-ar 0 of 12, fix-ar 12 of 12.
- Row 62: the ball and icon-box bounds are as written in the row.

## Left out, and why

- Every raw .hilog file (96 files, 50 MB) and the three hilog dumps diffs/exp*-hilog-start.txt (1.8 MB): raw device logs
  of the whole system, not needed in a public repository. From the dumps, only the app's CYLDBG counter lines are kept
  (diffs/exp*-counter-lines.txt).
- The hilog sections inside the faultlogs (34 sections), each marked "[hilog section removed: ...]".
- Screenshots no row or table needs (about 610, 69 MB).
- Build trees, tool scripts and the other step folders.

## Read with care

- Without the .hilog files these cannot be rechecked here: "checked in hilog" and the worker's own summary (7, 5, 9 frozen; 8, 6, 10 killed) in row 55.
  The THREAD_BLOCK lines that summary counted were in the removed hilog sections; the faultlogs' own Reason is APP_INPUT_BLOCK or LIFECYCLE_TIMEOUT,
  except row55/stepA/appfreeze-164841114.log, whose Reason is THREAD_BLOCK_6S.
- city-run1.jpeg and master/city-run1.jpeg show the launcher; city-run3.jpeg shows the splash screen although driver.out says responsive for that run.
- ohostest-base-zh-final.txt (21 Dec 01:04) shows 6 pass. Row 61's 2 pass and 4 fail is in the later ohostest-p5-base-zh.txt (02:26).
- base-zh-results.spliced-old.txt is spliced and must not be used (see MANIFEST.txt).
- The commit of the fix ball-*-bounds runs is not recorded (row 62 says so).
- The HAPs of the rtl runs also carried an uncommitted workaround (freeze-workaround-exp3-entry-width.diff).
