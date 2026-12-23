# PR 893: raw files of the Windows runs on 98b2290ca (22 Dec 2026)

Commit under test: `98b2290ca4299a4c43014c439d898e3078c5d0c4`, one commit on master `e927d86ed`. Own runs, not independent. Everything
was run on 22 Dec 2026 and nothing was run again for this folder; the files were copied from the disk on 23 Dec.

Device: HarmonyOS emulator "Mate 70 Pro", x86_64, API 21, 1316x2832, system OpenHarmony-6.0.1.112. The device clock is 5 hours behind
NZDT. HAPs: unsigned, plain emulator variant, no x86_64 engine for PAG or Rive.

There were two rounds. The first part of each file name says which one.

| Round | Time (NZDT) | What ran |
|:--|:--|:--|
| `gate1` | 15:56 to 16:52 | builds of 98b2290ca and master, whole ohosTest, frames, countdown and drag by hand, Node tests |
| `gate2` | 17:42 to 18:25 | a new build of 98b2290ca (now with the PAG sample), whole ohosTest once, countdown poll, back taps, 30 cold starts, tab switches |

## Results and their files

| Run | Result | Files |
|:--|:--|:--|
| Whole ohosTest, `gate1`: one warm-up, then 3 counted runs | 116 run, 0 failure, 0 error, each time | `gate1-warmup.log`, `gate1-run1.log` to `gate1-run3.log`; `.meta` = start, end, key flood count; `gate1-cases-*.txt` = time per case |
| Whole ohosTest of master, once | 95 run, 0 failure, 0 error | `gate1-master-run1.log`, `.meta`, `gate1-cases-master.txt`; `gate1-new-cases.txt` compares the case names |
| Whole ohosTest, `gate2`, once, on the new build | 116 run, 0 failure, 0 error | `gate2-head-full.log`, `.meta`, `gate2-cases-head-full.txt` |
| 30 cold starts, 10 each for City, Message and Me | all 30 switched to the tab; first page after 1.4 to 2.8 s; no new faultlog | `gate2-cold-tabs.out`, `.json`; `gate2-cold-pid-proof.txt` = 3 more starts with the process ids; `gate2-hilog-cold-excerpt.txt` |
| 5 rounds City, Message, Me, Message, City after one cold start | every page shown; no new faultlog | `gate2-cold-rounds.out`, `.json`; `gate2-faultlogs-after-block2.txt` = all fault files on the device afterwards |
| Frames | readouts taken while the frames were made | `gate1-evidence-abcde.txt`, `gate1-evidence.txt`; hashes of the pictures: `gate1-frames.sha256`, `gate2-frames.sha256` |
| Back taps on the four new ids | the id is on the page before the tap and gone after it; the tab bar of the entry page is there | `gate2-backids.txt` |
| Countdown by hand | 4, 3, 2, 1, then `state 2, left 0`; after Reset `state 0, left 0` | `gate1-hand-drive-w3.txt` |
| Drag by hand, cancelled with HOME | attempt 3: `cancelled true`; attempt 2 ended as a normal drag (`cancelled false`) | `gate1-hand-w4c.out` (attempt 3), `gate1-hand-w4b.out` (attempt 2) |
| Countdown read every 200 ms by a test case | 31 readings, equal to the time left, rounded up | `gate2-poll-run.log`, `gate2-poll-hilog.txt` |
| Builds | 0 ArkTS errors; ArkTS warnings 251 and 67 (master 251 and 75) | `gate1-build-*.out`, `gate1-*-build*.log`, warning lists `*.warn-*.txt`, `gate1-haps.sha256`; `gate2-build-head.out`, `gate2-build-poll.out` |
| Node tests | 282 pass, 0 fail in five modules | `gate1-node-*.log` |

The poll case is not part of 98b2290ca. It is one commit with test files only on top of it (branch `windows/pr893-evidence`,
`9e2acda4e`), so `gate2-poll-*` and `gate2-build-poll.out` come from that build.

One start in `gate1` failed: the system stopped the app at 16:30:40 because its start took too long (`LIFECYCLE_TIMEOUT`). The fault
file is `gate2-sysfreeze-113040.log` (device time 11:30:40); it holds no main-thread stack. It was read from the device in `gate2`.

The 17 pictures are in the folder above this one: `../harmonyos-893-*-98b2290ca.png`.

## What is missing

These files are gone or were never written. Nothing was rebuilt or run again to replace them.
- The hvigor logs of the two `gate2` builds: deleted with their build folders. Only the script output (`gate2-build-*.out`) is left.
- The HAPs of both rounds. The hashes of `gate1` are in `gate1-haps.sha256`; no HAP hash was noted in `gate2`.
- The output of `hdc install` and `aa start` in both rounds: not saved.
- The device logs (hilog) of the ohosTest runs, frames and cold starts: not saved, except the excerpts in this folder.
- The first attempt of the drag by hand, and a first try of the cold starts (stopped after 4 starts because its check could read an old
  layout file): output not saved.
- The layout dumps: each one replaced the one before it.
- The CPU load of the computer: not measured in these two rounds.
- The four other document checks of `gate1` printed nothing and ended with exit code 0, so there is no file for them.

Two fault files of the type `THREAD_BLOCK_6S` (12:38 and 12:39 device time) were also read in `gate2`. They are older than that round
and are not in this folder. Their names are in `gate2-faultlogs-after-block2.txt`. They do not come from 98b2290ca: its package was
removed at 16:47 NZDT (11:47 device time), and at 12:38 and 12:39 a mixed local package of other work was installed (corrected on 24 Dec;
the first version of this page said that the build was not known).

## Notes on the files

- `gate1-hand-drive-w3.txt` is a copy of the console output; its first line was added by hand.
- `gate1-build-head.out` says "PAG sample not fetched": the `gate1` HAPs were built without the PAG sample.
- User names, home paths and local folders are replaced by words in angle brackets, the at sign by (at), and one word in the names of system services by "tkn".
- `raw-sha256-98b2290ca.txt` gives the sha256 of each original file, says whether words were replaced, and whether the hash was already
  noted on 22 Dec. 44 of 70 were, and all 44 are equal.
- `SHA256SUMS-98b2290ca.txt` gives the sha256 of the published files.
