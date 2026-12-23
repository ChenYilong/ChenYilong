# PR 893: full HarmonyOS runs on eea451752 (24 Dec 2026)

Commit under test: `eea4517520efafdce77709638e6d1b4013fbd603`, tree `98ad69ad159c7115bdd66007b51251795a2c3f30`. The head of the pull
request was read before each of the blocks A1, A2, B and C and once after block D, and was this commit each time; for block E it was read after the lock was taken, with the same result. Own runs, not independent.

Device: HarmonyOS emulator "Mate 70 Pro", x86_64, API 21, 1316x2832, HarmonyOS 6.0.1(21). The device clock is 5 hours behind NZDT. All
times on this page are NZDT. Host: Windows, 16 logical processors.

Packages: unsigned, plain emulator variant, built from a clean `git archive` of the commit; PAG and Rive have no x86_64 engine, so their
items show the placeholder. `entry-emulator-unsigned.hap` sha256 `b53ca2143e31...`, `entry-ohosTest-unsigned.hap` sha256
`75ee1e34ef15...` (full values in `build/build-eea451752.out`). Every block hashed the two files again before it installed them.

## Results

| Block | Time | What ran | Result | CPU of the host during the test, mean / maximum |
|:--|:--|:--|:--|:--|
| A1, run 1 | 01:08 | whole ohosTest, load added | 116 run, 0 failure, 0 error | 61.2 % / 82 % |
| A1, run 2 | 01:11 | same | 116 run, 0 failure, 0 error | 64.7 % / 96 % |
| A1, run 3 | 01:14 | same | 116 run, 0 failure, 0 error | 62.2 % / 82 % |
| A1, run 4 | 01:16 | same | 116 run, 0 failure, 0 error | 64.4 % / 87 % |
| A1, run 5 | 01:19 | same | 116 run, 0 failure, 0 error | 64.9 % / 88 % |
| A2, runs 1 to 5 | 01:27 to 01:29 | `-s class CYLTagListFirstMeasure`, a fresh process each time, load added | 1 run, 0 failure, 0 error, five times | 38, 46, 75, 82, 53 % (one or two samples each) |
| B | 01:33 | whole ohosTest, quiet computer, no load added | 116 run, 0 failure, 0 error | 13.3 % / 20 % |
| E | 03:06 to 03:24 | 30 cold starts: City, Message, Me ten times each | 30 of 30 pass, 0 new fault files | 47.1 % / 96.9 % (mean of the 30 means / highest sample) |

A1 and A2 are two kinds of runs and are not added up. A2 is one class in a fresh process, not "first in a whole run".

- No case took longer than 11.2 s (limit 15 s). The slowest case is the same one in all six whole runs (10.6 to 11.1 s).
- `CYLTagListFirstMeasure` (limit 8 s, with its own wait of 1 s): A1 4.0, 4.0, 4.2, 3.6, 3.7 s; A2 3.7, 3.7, 3.5, 3.6, 3.2 s; B 3.1 s.
- No new file in the fault log folder of the device: 24 files before the first run and after every block, for all apps. No app freeze line in the
  device log, no key flood, no Recents event. The lists with names and times are in each block's folder (`faultdir-*`, `faultlist-*`).
- No run hung, none was repeated, none was left out.

### The load in A2

A2 did not hold the planned load of 55 to 70 % in every run. One run takes 5 seconds and the sampler writes a line every 5 seconds, so there are
only one or two samples per run, and two of them read 38 and 46 %. The mean from the first run to the last one, pauses included, is 60.6 %.

### Block B is not an idle run

The computer was quiet, but not idle: mean 13.0 % and maximum 24 % in the 3 minutes before, mean 13.3 % and maximum 20 % during the run. What kept it
busy during the run: a memory service of the coding tools (about 6 %), the virus scanner (2 %), WeChat DevTools (2 %), the emulator itself
(1.4 %). For comparison, from the earlier rounds of this pull request: run I on cf3713ebc 3.7 %, run B on 12818ec9a under 15 %.

## Cold starts (block E, 03:06 to 03:24)

Each start: stop the app, start it, wait for the tab bar, tap the tab, wait for its page, leave the app alone until 25 s after the tap. Then: is it still
the same process, is the page still there, and does a tap on the first tab bring its page. "Pass" needs all of these and no new file in the fault log
folder. Nothing was repeated or left out. Same commit and the same two packages; both files were hashed again before the installation.

30 of 30 starts pass. First page after 2.2 to 6.6 s, page after the tap 1.3 to 4.2 s, answer after 25 s 1.1 to 1.9 s. Each time includes at least one read of
the layout, so it is an upper limit.

| Start | Time | pid | First page after | Page after the tap | 25 s after the tap | Answers a tap after | CPU mean / maximum (samples) | New fault files | Result |
|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|
| City 1 | 03:06:23 | 24743 | 2.8 s | 2.7 s | same process, page shown | 1.3 s | 37.1 % / 54.3 % (7) | 0 | PASS |
| City 2 | 03:06:59 | 25403 | 3.8 s | 2.7 s | same process, page shown | 1.5 s | 61.9 % / 75.6 % (7) | 0 | PASS |
| City 3 | 03:07:37 | 26077 | 3.7 s | 2.4 s | same process, page shown | 1.5 s | 57.6 % / 66.7 % (7) | 0 | PASS |
| City 4 | 03:08:15 | 26773 | 3.1 s | 2.6 s | same process, page shown | 1.4 s | 40.9 % / 58.8 % (7) | 0 | PASS |
| City 5 | 03:08:51 | 27420 | 3.6 s | 2.6 s | same process, page shown | 1.4 s | 40.1 % / 62.0 % (7) | 0 | PASS |
| City 6 | 03:09:29 | 28091 | 3.3 s | 3.0 s | same process, page shown | 1.1 s | 45.4 % / 56.4 % (7) | 0 | PASS |
| City 7 | 03:10:07 | 28787 | 3.6 s | 2.6 s | same process, page shown | 1.7 s | 48.0 % / 57.6 % (7) | 0 | PASS |
| City 8 | 03:10:44 | 29459 | 2.9 s | 1.9 s | same process, page shown | 1.4 s | 52.2 % / 65.5 % (7) | 0 | PASS |
| City 9 | 03:11:20 | 30117 | 4.0 s | 1.9 s | same process, page shown | 1.3 s | 49.2 % / 72.4 % (7) | 0 | PASS |
| City 10 | 03:11:58 | 30752 | 2.4 s | 1.7 s | same process, page shown | 1.2 s | 36.7 % / 46.2 % (7) | 0 | PASS |
| Message 1 | 03:12:33 | 31415 | 3.4 s | 2.5 s | same process, page shown | 1.4 s | 44.4 % / 51.3 % (7) | 0 | PASS |
| Message 2 | 03:13:10 | 32057 | 3.8 s | 1.6 s | same process, page shown | 1.2 s | 43.4 % / 69.1 % (7) | 0 | PASS |
| Message 3 | 03:13:47 | 32742 | 2.2 s | 1.6 s | same process, page shown | 1.4 s | 37.3 % / 58.4 % (6) | 0 | PASS |
| Message 4 | 03:14:23 | 1509 | 3.3 s | 3.1 s | same process, page shown | 1.4 s | 35.7 % / 47.9 % (7) | 0 | PASS |
| Message 5 | 03:14:59 | 2365 | 2.6 s | 2.0 s | same process, page shown | 1.9 s | 54.0 % / 76.3 % (7) | 0 | PASS |
| Message 6 | 03:15:36 | 3075 | 6.6 s | 4.2 s | same process, page shown | 1.2 s | 65.1 % / 96.9 % (7) | 0 | PASS |
| Message 7 | 03:16:15 | 3685 | 6.1 s | 1.6 s | same process, page shown | 1.3 s | 38.8 % / 46.9 % (8) | 0 | PASS |
| Message 8 | 03:16:55 | 4291 | 3.0 s | 3.2 s | same process, page shown | 1.2 s | 43.2 % / 53.4 % (7) | 0 | PASS |
| Message 9 | 03:17:32 | 4962 | 2.9 s | 3.4 s | same process, page shown | 1.2 s | 45.0 % / 68.9 % (6) | 0 | PASS |
| Message 10 | 03:18:08 | 5698 | 2.5 s | 2.9 s | same process, page shown | 1.2 s | 46.6 % / 57.6 % (7) | 0 | PASS |
| Me 1 | 03:18:44 | 6402 | 2.4 s | 2.7 s | same process, page shown | 1.2 s | 45.3 % / 61.1 % (7) | 0 | PASS |
| Me 2 | 03:19:20 | 7068 | 3.4 s | 2.7 s | same process, page shown | 1.4 s | 41.3 % / 51.6 % (7) | 0 | PASS |
| Me 3 | 03:19:57 | 7715 | 3.2 s | 1.4 s | same process, page shown | 1.5 s | 44.7 % / 68.3 % (7) | 0 | PASS |
| Me 4 | 03:20:36 | 8374 | 3.4 s | 2.5 s | same process, page shown | 1.2 s | 53.3 % / 63.3 % (6) | 0 | PASS |
| Me 5 | 03:21:13 | 9035 | 3.6 s | 1.7 s | same process, page shown | 1.2 s | 54.2 % / 69.9 % (7) | 0 | PASS |
| Me 6 | 03:21:50 | 9672 | 3.4 s | 1.8 s | same process, page shown | 1.6 s | 64.5 % / 90.0 % (8) | 0 | PASS |
| Me 7 | 03:22:30 | 10327 | 3.6 s | 3.6 s | same process, page shown | 1.3 s | 46.1 % / 66.0 % (7) | 0 | PASS |
| Me 8 | 03:23:07 | 10961 | 3.1 s | 1.3 s | same process, page shown | 1.4 s | 65.8 % / 94.5 % (7) | 0 | PASS |
| Me 9 | 03:23:45 | 11628 | 2.5 s | 1.7 s | same process, page shown | 1.7 s | 41.3 % / 52.8 % (7) | 0 | PASS |
| Me 10 | 03:24:20 | 12200 | 3.5 s | 2.4 s | same process, page shown | 1.3 s | 35.3 % / 44.2 % (7) | 0 | PASS |

One start was made before the series to try the script. It is not part of the 30:

| Start | Time | pid | First page after | Page after the tap | 25 s after the tap | Answers a tap after | CPU mean / maximum (samples) | New fault files | Result |
|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|
| City 1 | 03:05:46 | 24107 | 3.7 s | 1.9 s | same process, page shown | 1.3 s | 39.4 % / 56.9 % (6) | 0 | PASS |

No load was added, but the computer was not quiet: mean CPU per start 35.3 to 65.8 %. The busiest programs in the samples were the emulator (about 13 %), WeChat
DevTools with a check of the Mini Program library (8 %), a memory service of the coding tools (7 %) and the virus scanner (5 %).

## Pictures and read values (block C, 01:36 to 01:43, and block D, 01:44)

| Step | Read from the layout | Picture |
|:--|:--|:--|
| Batch 2, animated item | ready `true`, failed `true`, loaded-failed `false`, missing-ready `false`; restarts 0, then 1 after the tap | `C/frames/harmonyos-893-c2-batch2-*` |
| Batch 3, vertical items | centred icon: 406 px left and 406 px right; leading icon: 14 px left, 798 px right | `C/frames/harmonyos-893-c3-batch3-vertical-*` |
| Batch 5, stop | progress 0.50, playing `false`, the same 2 s later | `C/frames/harmonyos-893-c5-batch5-stop-*` |
| Batch 5, last frame | progress 1.00, playing `false`, the same 2 s later | `C/frames/harmonyos-893-c5-batch5-last-*` |
| Batch 5, plain stop | progress 0.00, playing `false`, the same 2 s later | `C/frames/harmonyos-893-c5-batch5-plain-stop-*` |
| Five back ids | each is on the page before the tap and gone after it; the page that opens has `cyl-page-home` and `cyl-tab-home` | `C/frames/harmonyos-893-back-*`, `C/backids43.txt` |
| Countdown | `state 0, left 0`; running `state 1, left 5` in the picture; `state 2, left 0`; after Reset `state 0, left 0` | `C/frames/harmonyos-893-w3-countdown-four-states-*` |
| Drag cancelled with HOME | block D: `move 5, 2; endWithCancel 5, 2, cancelled true` | `D/frames/harmonyos-893-w4-cancelled-drag-*` |

**The first try of the cancelled drag failed.** In block C the injected finger movement lasted 5 s and was over before HOME came, so the line reads
`cancelled false`. That picture and its log are kept (`C/frames/harmonyos-893-w4-cancelled-drag-*`, `C/evidence43h.txt`). Block D repeats only this
step with a movement of 14 s.

## Starts that ran no test

- 00:48 to 01:03: the first start waited 15 minutes for an idle computer (mean of 3 minutes at most 12 %) and stopped. The computer stayed at 13 to 16 %.
- After that the limit before a block was changed: 20 % for A1, A2 and C, 16 % for B. This was done before any test had run.
- 01:05: the first try of A1 stopped at the installation. The script gave the installer a path it could not open. Nothing was installed
  and no test ran. The files are in `stopped-A1-0105`.

## Other work on this computer

Four other projects on the same computer started no build, emulator or test during blocks A1 to D. Two stopped at 00:15, one closed its emulator at 00:41,
one ended its test run at about 00:46. They were told to go on at 01:46. An Android emulator without a running app stayed open all the time.

## What could not be checked

- The installed packages were not compared on the device: the device shell cannot read the installed files. Known is only that the installer named the two
  files whose sha256 was taken just before.
- What the animation pictures show (frame 0.5, last frame, first frame) is a matter of looking at them; the numbers come from the controller.
- No run on a real phone, and none on arm64 with the PAG and Rive engines.
- This computer cannot create symbolic links. Unpacking the archive wrote copies of their targets instead and reported 2 errors
  (`build/tar-errors-eea451752.txt`, counts in `build/build-eea451752.out`).

## Files

- `A1`, `A2`, `B`, `C`, `D`, `E`: one folder per block (`E/cold25.json` = every value of the 30 starts, `E/cold25-trial.json` = the trial start). `*.log` = output of the test run, `*.meta` = start, end, counts, `*.cases.txt` = time per case,
  `install-*` = complete output of the installation, `device-*` = device information. Empty files mean that a search found nothing.
- `host`: the CPU samples (one line every 5 s from 23:40 to 01:43, and `cpu-sampler-E-*` for block E), the summary per run, the idle checks, the log of the chain. "IDLE" in
  `gate-*` and `run-all-*` only means "below the limit of that block".
- `scripts`: everything that ran. `build`: the output of the build and the hvigor logs (0 ArkTS errors; 251 and 67 ArkTS warnings).
- User names, home paths and local folders are replaced by words in angle brackets, and the at sign by (at). `raw-sha256-eea451752.txt` gives the sha256
  of each original file and says whether words were replaced. `SHA256SUMS-eea451752.txt` gives the sha256 of the published files.
