# PR 895: Android emulator steps (24 Dec 2026)

Commit under test: `b9e6202e1094757328be3f76064c7045fe3bb81c`. Its folder `Example-Android` is the same tree (`214962e7a54b`) as in the pushed
Android commits up to `b98798d93`. Later commits of the series up to 24 Dec, 12:00 add tests and documents only (`cyltabbar/src/main` and `app` are unchanged).
Own runs, not independent.

Device: Android emulator, API 37, x86_64, 1080x2400, density 420, build variant debug. APK sha256
`9cc2a23954bf96071ac7d66fe4047058d288f41250ada8df19f0a8b9e7f6e6fd`; the same file in every run. Times are NZDT.
Page: Symmetric PlusButton in the example app. The step list is `steps.md`, every value read is in `logs/results.jsonl`.

"By eye" means: the script checked what can be read from the layout, and the pictures were judged by a person's or an agent's eye, not by a program.

## Results

| Steps | Result |
|:--|:--|
| A2, A3, A4, A7 to A18 (sheet, drag, stored order, restore, ways to close, background, rotation, PlusButton page) | PASS |
| A1, A6 (three styles, the bar after a move) | as specified, by eye |
| B2, B5, B7, B9 (card of the PlusButton, padding and row, own bar without rows, drift) | PASS |
| B1, B3, B4, B6 (card of a tab and of More, closing, fade) | as specified, by eye |
| C8 (keyboard focus) | PASS |
| C1, C2, C4, C9 (dark and light, font scale 2.0, animations off, German header) | as specified, by eye |
| **C3 (right to left, Arabic)** | **one fault found**, see below |
| A5, B8 (a second finger) | not possible here: the emulator gives the shell no raw multi touch. Unit tests only |
| C5, C6, C7 (TalkBack) | not run: they need a person. Unit tests only |

### C3: the fault

The bar, the sheet and the card are mirrored and the library's texts are in Arabic. In the sheet, however, row titles in Latin letters stand at the
left end of the row, against the grip, instead of beside the icon; "Home" touches the pinned label (`pictures/c3-sheet-arabic-try2.png`). The
card is right (`pictures/c3-card-arabic-try2.png`). The script's checks did not cover the title, so its line in the log reads as good; the picture
shows the fault. It is repaired in the later commit "repair the Android sheet, card and tab states". Checked again
on 25 Dec on an API 34 emulator, debug build: the titles start beside the icons (`pictures/c3-sheet-arabic-repaired-api34.png`).

### First tries that failed

A1, A2, A4, A10, A11, A14, A15, A16 and C2 failed at first (C2 twice). In each case the step script was at fault, not the app: it looked for texts
in the wrong letter case, counted bar buttons behind the sheet as rows, or gave up scrolling before the example's row was in view. C3 and C9 were
"not possible" in the first way (a system switch) and ran with the app's language set per app. After the script was repaired the steps ran again on
the same APK. All tries are in the log.

## Not covered

- Any API level other than 37, a real phone, a tablet or split screen.
- The badge dot on "More": the example page sets no badge. Unit tests only.
- React Native and Flutter hosts.

## Files

`pictures/` unchanged screenshots and one recording; `logs/`; `scripts/run.py`; `raw-sha256.txt` lists the hash of each original file and says
which log had words replaced (paths and names of this computer); `SHA256SUMS.txt` covers the published files.
