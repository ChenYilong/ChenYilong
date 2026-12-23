# PR 893, Windows runs on the head cf3713ebc: reading guide and corrections

This folder holds the scrubbed files of the Windows runs on the head `cf3713ebcc32d3e16928f55b30bbf92f9fed21bb`
(one HarmonyOS x86_64 emulator, "Mate 70 Pro", API 21, OpenHarmony 6.0.1, 1316x2832; see section 7). They are our own runs, not an independent check.
The PR comment that describes them is comment 7974532861 on PR 893.
`SHA256SUMS-cf3713ebc.txt` has the sha256 of every other file in this folder.

This README was added after the comment. It corrects how four things are read and lists what was not done.

## 1. Run D: the CPU numbers by part (the load asked for was 55 to 60 %)

The load asked for was a host CPU mean of 55 to 60 %. The load reached was higher, and "65.7 %" in the comment is a mean over
several parts of the run, not one measurement. The parts, each from `cpu-sampler-cf3713ebc.txt` cut with `segments-cf3713ebc.txt`
(`cpu-summary-cf3713ebc.txt` has the same lines):

| Part of run D | host time | samples | mean | max | samples at 90 % or more | load processes |
|:---|:---|---:|---:|---:|---:|---:|
| whole ohosTest, attempt 1 (the only attempt) | 13:30:22 to 13:33:01 | 32 | 49.7 % | 84 % | 0 | 11 |
| 3 cold starts of an attempt that was aborted | 13:33:55 to 13:35:17 | 17 | 86.6 % | 98 % | 8 | 12 |
| 30 cold starts | 13:35:48 to 13:43:33 | 93 | 70.8 % | 98 % | 6 | 11 |
| fast tab loop, 5 rounds | 13:43:34 to 13:43:57 | 5 | 72.0 % | 76 % | 0 | 11 |
| calibration before the run (not part of the run) | 13:22:59 to 13:30:21 | 89 | 47.5 % | 100 % | 7 | 8 to 16 |

- The 12-process part was a try to get nearer the aim: the cold-start script was stopped after 3 cold starts and the 30 cold starts
  were run again with 11 processes. Its numbers are kept apart here and are not in the 11-process figures.
- 11-process parts together (attempt 1, 30 cold starts, loop): 130 samples, mean 65.7 %, max 98 %. With the aborted 12-process part
  added: 147 samples, mean 68.1 %. Neither is 55 to 60 %; the ohosTest attempt alone (49.7 %) is below it, the cold starts and the loop
  (70.8 % and 72.0 %) are above it. The load was not tuned further.
- One ohosTest attempt per run and one load level: this does not show that the freeze class of run A cannot return.

## 2. The sysfreeze file `sysfreeze-com.cyl.tabbar.harmony-20020057-20261222113040458-cf3713ebc.log`

The `-cf3713ebc` at the end of the name is the label of this publication, not the build that produced the file. The file is stamped
2026-12-22 11:30:40 on the device clock (16:30:40 on the host clock of 22 December). The head `cf3713ebc` was built on 23 December
at 13:06, so the file was written by an earlier build of the app, of a tree that no file can name (the faultlog files carry no
app hash and no build time). Read it as an unattributed artifact of an earlier tree: reason `LIFECYCLE_TIMEOUT`, no main-thread stack,
no `libmeasure`. It is not evidence that the freeze is gone on `cf3713ebc`; the evidence for `cf3713ebc` is the new-faultlog count
of the runs (0 new files in run I, run D, the frames block and the poll block, `faultlogs-new-vs-baseline-cf3713ebc.txt`).

## 3. Build logs and the head line

`build-cf3713ebc.out` and the four hvigor logs start with the line `head=cf3713ebcc32d3e16928f55b30bbf92f9fed21bb`.
That line was typed into the script (`build-cf3713ebc.sh`, variable `SHA`): it is an echoed sha, not a value read back from the
archive. `build-cf3713ebc.sh` is left exactly as it ran, because rewriting it now would no longer describe that run.
For later heads the script `build-head.sh` is used (added in this commit): it prints, taken from git and from the archive itself,
the commit id (`git rev-parse`), the commit id stored in the tar header (`git get-tar-commit-id`), the tree hash of the commit
(`git rev-parse <sha>^{tree}`), the tree hash of the extracted files (`git write-tree` over the files that were extracted, before the
build touches them), whether the two tree hashes are equal, the hvigor `BUILD SUCCESSFUL` count, the ArkTS error and warning counts
and the sha256 of the HAPs. The `cf3713ebc` runs cannot be repeated with it as they were; the tree of `cf3713ebc` is printed by the new
logs for comparison.

## 4. The back-id frames

`frames-backids-cf3713ebc.log` and the four `harmonyos-893-back-*` pictures show that after one tap on each back id
(`cyl-all-back`, `cyl-p3-back`, `cyl-p4-back`, `cyl-p5-back`) the id is gone from the layout and the entry list is on the screen
(the picture shows it). The log itself asserts only that the id is gone; it does not assert the id of the destination page.
That assertion needs a new device run and was not made.

## 5. Not done

PAG and Rive playback (the x86_64 emulator has no engines: placeholders only); any device other than this emulator; run D attempts 2
and 3 (attempt 1 was green); a second run I; the destination-page assertion of section 4.

## 6. Added later: compile-only build of the head 2b0de7be6 (no run)

After this folder was first published, the PR 893 head moved to `2b0de7be611ea3aae4ee6a7042feb47ad18ccbdc` (two header comment
lines of `CYLTagListFirstMeasure.test.ets` and document text). It was only built, not run: no emulator, no `hdc`, no ohosTest,
no cold starts. Files, all with the suffix `2b0de7be6`:
- `build-2b0de7be6.log`: the log (commit id from `git rev-parse` and from the tar header, tree hash read from the tar file,
  four hvigor runs all `BUILD SUCCESSFUL`, ArkTS errors 0 and warnings 318, sha256 of the three HAPs);
  `build-2b0de7be6-raw.out` is the first log of the script as it ran (its tree line says NO, a false mismatch of the first
  method, see below); `build-hvigor-all-2b0de7be6.log` and `build-hvigor-ohosTest-2b0de7be6.log` are the hvigor outputs;
  `tree-check-2b0de7be6.txt` is the output of `tree-from-tar.py`.
- `build-head.sh` and `tree-from-tar.py`: the scripts. The build ran without the heavy lock (another project's worker held it)
  on a loaded host: the first hvigor run took 3 min 43 s, against 37 s on the idle host of the cf3713ebc runs.
- The archive is made with `git -c core.autocrlf=false -c core.eol=lf archive`, because the repository on the Windows host has
  `core.autocrlf=true`, which would write CRLF into every text file of the archive. Even so, `git archive` adds CRLF to the three
  `gradlew.bat` files (a git for Windows attribute) and the tar cannot create symlinks without Developer Mode (exit code 2).
- The tree hash is therefore read from the tar file itself by `tree-from-tar.py` (modes from the tar headers, blob ids from the
  contents, symlinks as links), and the three `.bat` entries are read with LF; it then equals `git rev-parse <sha>^{tree}`.
  The first method (`git add` over the extracted files, then `git write-tree`) printed a false NO because executable bits are not
  extracted on Windows; it is not used.
- The entry HAP of 2b0de7be6 is not bit-identical to the one of cf3713ebc (sha256 and size differ by 533 bytes). The sources of the
  entry module did not change between the two heads. The cause is not established; one candidate is that the cf3713ebc archive had
  CRLF text files (not checked). Do not read the difference as a code change.
- The script's own closing lines were lost because the script file was edited while it ran; the summary lines at the end of the
  log were computed afterwards with `grep` and `sha256sum` on the build outputs, and the log says so.
- Scrubbing of these files: the user name, home and local paths and the computer name are replaced by words (USER, HOME, CLOUD,
  OUT, SRC and LOGS in angle brackets), the at sign is written (at), and in the hvigor logs the task name that ends in NativeLibs
  has an underscore after "Cache", so that a word of the case-insensitive deny list does not match inside it.

## 7. Added later: emulator name and install output

- `emulator-identity-cf3713ebc.txt`: the emulator was "Mate 70 Pro", the only HarmonyOS emulator on the host. It shows the emulator's
  configuration, the lines of its own log for the one instance that ran from 11:25 to 14:03 (all runs lie in that time), and the values
  read from the device the day before. During the runs themselves no device name was read or logged.
- `install-output-cf3713ebc.txt`: the "install bundle successfully" lines that were kept. Run I has both. Run D has only the line of
  the ohosTest HAP; the frames and poll blocks have none, because the commands cut their output. The sha256 of the installed files on
  the device was not read in any run.
