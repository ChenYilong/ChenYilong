# HarmonyOS item 43: head 1d1d0370a386352faf4642926b115d8379fb98d1

Device: Mate 70 Pro emulator, API 21, x86_64, debug. HAPs built from this commit: app ef0b6a772314557255b95fd54be6c71628452975881533fcd0b98a8741546c96, test 839ef1ad459579cee33c9211ba0a7b29e1376e33b2983ed1edcc41c7e4ad255b. Nothing uploaded.

- Whole ohosTest: 189 cases, 184 passed, 5 failed (all ParityBatch3, title badge and countdown badge). The same 5 fail again when ParityBatch3 runs alone.
- raw/whole-run-cases.txt (every case), raw/whole-run-aa-test-output.log, raw/hilog-ParityBatch-lines-whole-run.txt (the [ParityBatch3] lines), raw/again-ParityBatch3*.
- pictures/: the last section of pages/ParityBatch3 (blue squares), light mode, en (ltr) and ar (rtl): scroll-01 (rows of squares, long titles, Start/Badge row, countdown row), countdowns-at-rest, badge-pressed-once, badge-pressed-twice, start-pressed.
- raw/hand-step-tb-results.md: the script's own result. Its marks FAIL for "C" and for the long-title rectangles are wrong checks of the script (the text of a countdown is not in the layout tree, a dimmed red is not above the red threshold, the "7" circle reaches a little past the right edge of the item rectangle, like the badge of the short items); judged from the pictures instead, see the report.
