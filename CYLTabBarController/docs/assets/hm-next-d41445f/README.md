# HarmonyOS next round: whole ohosTest runs on Windows

Branch `feat/hm-animated-item-next`. Device: Mate 70 Pro emulator, x86_64, API 21 (HarmonyOS 6.0.1), 1316 x 2832. No phone was used.
Each head was built from a clean git archive of the commit. All times are 24 December 2026, NZDT; device logs are five hours behind.

| Head | Whole run | Cases | Passed | Failures | Errors | Host CPU during the run |
|:---|:---|---:|---:|---:|---:|:---|
| b3119516c | from 05:08 | 162 | 133 | 5 | 24 | mean 17.8 %, highest sample 33.9 % |
| d41445f40 | 05:41 to 05:48 | 164 | 161 | 3 | 0 | mean 24.9 %, highest sample 46.6 % |
| 7b49aae7f | 08:23 to 08:28 | 164 | 160 | 4 | 0 | mean 12.3 %, highest sample 24.3 % |

On b3119516c one case (batch 5, didStop) ran into the 15 s limit of the test framework, and its open driver call made the cases after it
fail with "uitest-api dose not allow calling concurrently"; that explains most of the errors. The whole suite was therefore run a
second time in the same block: 135 passed, 6 failures, 21 errors (`b3119516c/again-1-1.log`).

No run had a new fault file, a freeze line or a recents event. Builds of the last two heads: 0 ArkTS errors, 249 warnings (app) and
67 warnings (ohosTest).

## Failures on 7b49aae7f

Each suite was run again alone, in a fresh process, and gave the same failures.

- ParityBatch4, "a vetoed vertical swipe that starts on an item scrolls the parent Scroll" and "a vertical swipe that starts on an item with
  drag off scrolls the parent Scroll": the label went up 0 px. The same two cases failed on d41445f40.
- ParityBatch5, "stopAnimation() shows an own builder's animation again after it ended" and "showAnimationLastFrame() shows an own builder's
  animation again after it ended": "the still image is hidden while the pass runs: opacity 1". Both passed on d41445f40. The files that differ
  between the two heads are test and demo files of batch 3 and the shared test helper, no library file.

The two batch 5 cases read the opacity right after the tap on Restart, without a wait. Time from the handled finger-up to that read, from the
device log (folder `own-builder`):

| Case | d41445f40 (passed) | 7b49aae7f, whole run (failed) | 7b49aae7f, alone (failed) |
|:---|---:|---:|---:|
| stopAnimation() | 24 ms | 19 ms | 15 ms |
| showAnimationLastFrame() | 27 ms | 14 ms | 12 ms |

One frame is 16.7 ms at 60 Hz. The reading that fits is that the test reads before the next frame is drawn. It is not proven by a changed test.

## Other results on 7b49aae7f

- No case ran into the limit of 13000 ms. The longest took 10987 ms (ParityBatch4, "a countdown reports start once, ticks, and finish once").
- ParityBatch3 passed completely, "vertical items in a row" included.
- Badge with `iconHidden`: hidden box 343 x 294 px, 0 red pixels, hash c2f671ed; shown box 315 x 266 px, 3132 red pixels, first at x 251,
  y 72, hash 6ae31ed1. This case failed once, in the first whole run of b3119516c, and passed in every later run.
- After the run, on a device set to Chinese and without a language option, the app is Chinese (`language-after-run.png`).

## Not covered

- The installed files could not be compared by hash on the device, because its shell cannot read the install folder. The hashes of the built files
  equal the build output (`host/hap-check-*.txt`).
- The hand steps, a phone, a tablet and a screen reader.

## Files

One folder per head: raw output of the whole run and of the repeated suites, the list of all cases with durations, build output, CPU samples.
`scripts` holds the scripts. In text files, private paths and names were replaced by words; `raw-sha256.txt` lists the hash of each original.
