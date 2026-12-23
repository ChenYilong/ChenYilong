# More sheet, Mini Program steps MP1 to MP15 in the simulator (commit 4809d74e1)

Environment of every step unless a step says otherwise: WeChat DevTools Stable 2.02.0 (file version of the program), simulator device "iPhone 12/13 (Pro)" (390 x 844, the page area of a pushed page is 390 x 753 CSS px), simulated WeChat 8.0.5, base library 3.18.1, text size setting 16 (the default, "fontSizeSetting"), light theme. No phone was used. Touches go through the DevTools input path (`automation_element_action` touchstart, touchmove, touchend and tap with x and y), not by calling handlers; the page was opened with `wx.navigateTo` (or `reLaunch` for the scratch page) because the way to the page is not under test. Values were read from the page and the component data through `automation_evaluate` and selector queries.
Scratch projects (outside the repository): <LOGS>/r62-ex (the shipped example of 4809d74e1, page `pages/more-sheet`), <LOGS>/r62-nc (the same with a page that has native components under the sheet), later <LOGS>/r62-ex-probe (the same with event probes). Scripts: <LOGS>/r62-*.js. Pictures: only "Tab A" to "Tab G", no user name and no path in the frame.

## MP1 Tap "More", long press "More"
Did: real tap on the More slot (362, 695) of the page's own bar; later Done, then a real hold of about 1 s (touchstart, touchend) on the More slot.
Saw: the sheet opened with its top at 301 and a height of 452 px, 60.0 percent of the 753 px page height; page selection stayed `tabA`, the bar's selected key stayed `tabA`, `chosen` stayed empty (nothing selected, no event of the page). The long press opened the card of the folded tabs (Tab F, Tab G), `cylSheetOpen` false, the catcher up, selection unchanged.
Result: PASS.
Files: more-sheet-mp1-medium-open.png, more-sheet-mp1-longpress-card.png (the card rows read from `cylCardRows`).

## MP2 Grabber tap, swipe up, swipe down at large, swipe down at medium
Did: grabber tap at (195, 313); swipes of 90 px with six touchmoves on the head (not on a button); the heights were read from the bounding rect of `.cyl-sheet` after each step (script <LOGS>/r62-mp2.js, log mp2-readings.txt).
Saw: opened: medium 452 px (60.0 percent); grabber tap: large 693 px (92.0 percent, top 60); swipe down at large: medium; swipe up at medium: large; grabber tap at large: medium; grabber tap at medium: large; swipe down at large: medium; swipe down at medium: sheet gone (`cylSheetOpen` false), selection unchanged.
Result: PASS. (A tap on the grabber at large returns to medium; the document says only that a tap goes to large, so the toggle is a finding of fact, not a defect.)
Files: more-sheet-mp2-large.png, mp2-readings.txt.

## MP3 Drag a row; divider, locked row, lock icon; saved order after a restart
Did: sheet at large; real drags on the grips (touchstart, 8 touchmoves of 14 px, touchend): Tab B down by two rows; Tab D by 400 px up over the locked row; Tab E down across the divider. Then Done. Then the project window was closed and opened again (new Mini Program instance, DevTools stayed up; storage kept by DevTools), the page opened again and the sheet opened (script <LOGS>/r62-mp3a.js and r62-mp3b.js).
Saw: before: list Tab A (locked, lock icon 14 x 18 at the row's right, text "Pinned"), B, C, D, E, divider "Not in the bar", F, G, no stored value. During a drag the dragged row floats and the row it left shows as a gap. After drop 1: order A C D B E F G (the page text "Order" the same; stored at once). Drop 2: Tab D stopped right under the locked row: A D C B E F G, the locked row never passed. Drop 3: A D C B F E G, the divider after the fifth place (Tab E now folded). After Done the bar read A D C + B F More. After the restart the stored text was `["tabA","tabD","tabC","tabB","tabF","tabE","tabG"]`, the bar read A D C + B F More, and the sheet listed A D C B F | E G and opened at medium (452 px).
Result: PASS.
Files: more-sheet-mp3-dragging.png, more-sheet-mp3-after-drops.png, more-sheet-mp3-after-restart.png.

## MP4 Screen reader
Did: DevTools has no screen reader, so only the rendered attributes were read (`wxml` of the bar with the sheet inside, script <LOGS>/r62-mp4.js, output mp4-aria.txt), once with Tab A current and once after the page selected Tab C while the sheet was open.
Saw: the sheet has `aria-role="dialog"`, `aria-modal="true"`, `aria-label="More"`; the title and the divider are `heading`; every row is `aria-role="button"` with a label of its title ("Tab A, Pinned" for the locked row, the pinned text and the lock mark are `aria-hidden`); each movable row has two step buttons with the labels "Tab D, Move up" and "Tab D, Move down" (no `aria-hidden`); every grip is `aria-hidden`; Done is a `button`. `aria-selected` is true on the row of the current tab (Tab A), and after the page selected Tab C with the sheet still open it was true on Tab C and false on Tab A.
Result: PASS for the attributes and roles; the spoken result, the focus order and the real use of the step buttons by a reader: NOT POSSIBLE HERE (no screen reader in DevTools; the step buttons are 1 px boxes stacked at one corner, so a touch cannot reach them; the move by step is covered by unit tests only).
Files: mp4-aria.txt.

## MP5 Clipping and native components under the sheet (E19)
Did: scratch page <LOGS>/r62-nc/pages/nc with eight native components at fixed places under the sheet area (input, textarea, canvas type 2d, canvas with canvas-id (legacy), map, video, live-player, camera); sheet opened at medium and at large; picture; real taps on the middle of each component; page handlers on each component counted the taps (script <LOGS>/r62-mp5.js). One more run with `z-index: -1` on the 2d canvas.
Saw: input, textarea, the legacy canvas, map, video, live-player and camera are covered by the sheet at medium and at large (picture: only the rows show). The canvas with `type="2d"` is drawn OVER the sheet (a red box over the rows Tab A and the explainer at medium; over Tab E and the divider at large), and also with `z-index: -1`, so it is drawn in a layer above all views. No tap reached any component (the component handlers logged nothing in 16 taps); the taps hit the sheet (a row was chosen or the head took them).
Result: FAIL in the simulator for the 2d canvas (drawn over the sheet; the library cannot change the layer of a page's component); PASS for the other seven in the simulator. The simulator draws input and textarea as web elements and map, video, live-player and camera as placeholder boxes, so the cover of those seven says little about a phone; a phone is NOT POSSIBLE HERE. E19 stays open for a phone.
Files: more-sheet-mp5-medium-over-native.png, more-sheet-mp5-large-over-native.png, more-sheet-mp5-canvas2d-zindex-minus1.png.

## MP6 Largest text, right to left, dark mode
Did: (1) largest text: DevTools has no setting for the WeChat font size and the tool mock of `getAppBaseInfo` returned an empty object to the page, so `wx.getAppBaseInfo` was wrapped inside the page's own JavaScript context to report `fontSizeSetting: 26` (the other fields as the simulator reports them); the component read it at each opening. The simulator reports `platform: devtools`, so the standard is 16 and the scale is 26 / 16 = 1.625 (the same factor as the largest Android setting; a 17 standard of iOS is not simulated). (2) dark mode with `simulator_set_darkmode` dark (the page reloads), the sheet and the card opened. (3) right to left: the page's own direction switch (`rtl` data of `pages/more-sheet`, which writes `direction: rtl` into `page-meta`), the bar mirrors itself, the sheet opened from the mirrored More slot. Scripts <LOGS>/r62-mp13b.js, r62-mp6a.js, r62-mp6b.js.
Saw: largest text: `--cyl-sheet-text: 27.625px`, small 21.125px, scale 1.625, row 60 px (56 at the standard), divider 54 (44), explainer 106 (54), title 40 (25), Done 56 (41), lock mark 23 x 29 (14 x 18), "Restore order" wraps to two lines; the grabber stays 88 x 24; the sheet stays 452 and 693 px. Dark: `isDark` true on the sheet, the bar and the card, dark sheet and rows, icons tinted `#a9a9aa` in the sheet and in the card. Right to left: Done at 16-60 (330-374 at left to right), the grips at 16-60, the lock at 83-97 (293-307), "Restore order" on the right, the rows' texts and icons mirrored; a drag of the first movable row one place down moved it (order A C B ... to A B C ...); Done tapped at its mirrored place closed the sheet.
Result: PASS (the 1.625 scale of the largest Android size; the largest iOS size and a phone: NOT POSSIBLE HERE).
Files: more-sheet-mp13-s26-medium.png, more-sheet-mp13-s26-large.png, more-sheet-mp6-dark-medium.png, more-sheet-mp6-dark-large.png, more-sheet-mp6-dark-card.png, more-sheet-mp6-rtl-medium.png.

## MP7 A row chosen: the sheet closes, then the tab is selected (login-required tab included)
Did: scratch copy <LOGS>/r62-ex-probe of the example whose bar writes every touch handler, sheet handler and emitted event into a log (probes only; the page also marks Tab G as login-required and has a logged-in switch). Real taps on the More slot and on a row.
Saw: Tab E (a folded tab): `barOpenSheet`, then at the tap `sheetClose` (route choose), `finishSheet`, `sheetChoose`, `barTap`, `emit:select(tabE)` in this order within 12 ms; afterwards `cylSheetOpen` false, the page and the bar selected `tabE`. Tab G, logged out: the same chain ends in `emit:loginrequired(tabG)` and the page's `loginrequired` handler; selection stayed `tabE`; the sheet was closed. Tab G logged in: `emit:select(tabG)`, selected `tabG`.
Result: PASS.
Files: none needed (values from the log, script <LOGS>/r62-mp7.js).

## MP8 Tabs set again while open; the page shown again after another page changed the key
Did: sheet open, then (a) the page set the same tabs again (a copy of the configuration), (b) the page changed the tab count 7 to 5 through its own handler, (c) a pushed page (`pages/pushed`) was opened over the page, the page's `tabOrderStorageKey` was changed to a second key whose stored order was different, the pushed page was left again (script <LOGS>/r62-mp8.js).
Saw: (a) the sheet closed, the bar kept its tabs; (b) the sheet closed, the bar showed 5 tabs; (c) after the return the bar showed the second key's order (A G F + E D More) and the sheet listed A G F E D | C B, the first key's order was not shown.
Result: PASS. The changes of (a) and (b) were made by setData of the page as a host app does, not by a touch.
Files: more-sheet-mp8-key-changed-sheet.png.

## MP9 Reordering off and a tab without an identifier: the plain list, nothing stored; the debug switch on
Did: real tap on the page's "Reordering" switch (off); a tab without an identifier by setting the configuration again with the identifier of Tab C removed; the debug switch of `cyl_more_sheet_debug.js` turned on in the scratch copy of the package only, then the console was read.
Saw: reordering on: 7 rows, 6 grips, divider, explainer, lock. Reordering off: 2 rows (the folded Tab F and Tab G), no grip, no divider, no explainer, no Restore, no lock, a swipe over a row moved nothing; storage empty. A tab without an identifier: the same plain list, storage empty. With the switch on the console showed "CYLTabBarController: the More sheet cannot reorder: reordering is off." and "... every tab needs its own explicit identifier." The switch is off in the source tree.
Result: PASS.
Files: more-sheet-mp9-reordering-on.png, more-sheet-mp9-reordering-off-plain.png, more-sheet-mp9-no-identifier-plain.png.

## MP10 The example page (the shipped example, <LOGS>/r62-ex)
Did: real taps on the tab count pills 3 to 8, on the two switches and on the reset button; real drags on a grip; storage read through `wx.getStorageSync`.
Saw: 3 tabs: bar A + plus + More, the sheet lists A | B C. 4: no More, nothing folds. 5: A B + plus + C + More, sheet A B C | D E. 6: no More. 7: A B C + plus + D E + More, sheet A B C D E | F G. 8: no More (all nine slots fit). Save switch on: a drag stored the new order (A C B D E F G); the switch off: key empty, a drag moved the rows but stored nothing and the old text was gone; on again: stored again. The reset button: storage cleared, the bar went back to A B C + plus + D E + More, the page's order text back to A to G. Reordering switch off: the sheet had 2 rows, no grips, no divider.
Result: PASS.
Files: more-sheet-mp10-tabs3.png, more-sheet-mp10-tabs5.png, more-sheet-mp10-tabs7.png, more-sheet-mp10-after-reset.png.

## MP13 Largest text size (see also MP6)
Did: font scale as in MP6 (setting 26, scale 1.625, compared with the standard 16); real drags; real swipes on the list; colour from the component data.
Saw: texts and heights grow (see MP6); with the larger rows a drag of the second row two rows down (120 px = 2 x the 60 px row height) landed it two places lower (A D C B F -> A C B D F), the row under the finger; with the list swiped to the end the last row ends at 719 and the safe box of 34 px fills 719-753 at medium and at large (also at the standard size at medium; at large and the standard size the list is short and the gap is 135); the icons are tinted with the same value as the card's rows (`#616161` in light, `#a9a9aa` in dark); the lock mark is 23 x 29 against 14 x 18 (x 1.64).
Result: PASS.
Files: more-sheet-mp13-s26-after-drag.png, more-sheet-mp13-s26-medium-bottom.png, more-sheet-mp13-s26-large-bottom.png, more-sheet-mp13-s1-*.png.

## MP11 A host `bind:longpress` on the bar: a hold of 340 ms or more still acts as a tap
Did: the scratch copy of the shipped example (<LOGS>/r62-ex-probe) with `bind:longpress` on the bar (the page's own handler, so WeChat sends the native long press) and probes in the bar, the sheet and the card. Every target was touched with real coordinate touches (touchstart, then touchend a few ms of request spacing later, gap 0 to 100 ms, 700 ms more once a 340 to 499 ms hold had been seen). The hold is read from the probe's own time stamps (touchstart to touchend), not from the gap. All tries, with their holds and events, are in <LOGS>/r62-mp/mp11-tries.jsonl. Scripts: <LOGS>/r62-mp11.js, r62-mp11b.js.
Saw (tries / holds in ms / acted as a tap):
- veil: 7 tries, holds 609 634 1016 700 590 760 373; all 7 closed the sheet (373 is in 340-499).
- grabber: 6 tries, holds 1313 783 1465 727 898 460; all 6 switched the height (460 in range).
- Done: 3 tries, holds 157 410 1057; all 3 closed the sheet (410 in range).
- row: 6 tries, holds 726 823 1074 589 697 432; all 6 closed the sheet, then the tab was selected (432 in range).
- card row: 2 tries, holds 465 1564; both chose the row and closed the card (465 in range).
- Restore order: 24 tries (one lost its touchend), 23 acted as a tap, holds from 181 to 1148 ms (22 of them 500 ms or longer, all restored the order); no hold between 340 and 499 ms was reached in 24 tries, so the 340 to 499 range is NOT covered for this button (the same handler as the other buttons: shTouchStart, shTouchEnd, shRestore).
- grip: 14 tries (holds 341 to 1548 ms, 3 of them in 340-499, no move, hold and tap only): the list never changed, no reorder event.
- step button: NOT POSSIBLE HERE. The step buttons are 1 x 1 px boxes stacked at the top-left corner of the list for a screen reader; a real touch at their corner lands on the row under it (the first 14 tries and 3 more ended in `shRowTap(row)`, and the tab of that row was chosen). A reader's activation cannot be sent through DevTools.
Result: PASS for veil, grabber, Done, row, card row (a hold of 340 to 499 ms and of 500 ms and longer) and for the grip (does nothing); Restore order PASS only for 500 ms and longer (340-499 not reached); step button NOT POSSIBLE HERE.
Files: <LOGS>/r62-mp/mp11-tries.jsonl.

## MP12 Two fingers
Did: tried to send a second touch point. The DevTools input path (`automation_element_action`) sends one real touch point with x/y; touches arrays go only with a selector and are sent to the element as an event, not through the page's input path. I held a real finger on "More" (the card opened), then sent a touchstart with two touch points to the card row by a deep selector (two selectors tried).
Saw: the call reports success, but no handler of the card or the bar ran (the probe log stays at the first finger's events), so the second finger never reached the card.
Result: NOT POSSIBLE HERE (one real finger only). The node tests of the component read two touch points in one event (cyl_tab_bar_two_fingers.test.js, cyl_more_sheet_gestures.test.js); they are not a simulator result.
Files: none.

## MP14 A swipe on the veil, the head or the explainer does not scroll the page behind
Did: scratch copy with 1600 px of content below the bar so the page scrolls (scroll height 2023 px); text size setting 26 (scale 1.625); real swipes (touchstart, touchmove, touchend through the input path) on the page, then on the veil, on the explainer and on the head with the sheet open at medium; the page's scroll offset read through `wx.createSelectorQuery().selectViewport()`. Scripts: <LOGS>/r62-mp14.js, r62-mp14c.js.
Saw: sheet closed, swipe up 250 px on the page: the page scrolled 248 px. Sheet open: swipe up 150 px on the veil: the page scrolled (offset 152); swipe on the explainer: it scrolled again (194, then 182); swipe on the head: 212. As a control, a plain full-screen overlay of the page with `catchtouchmove` on it (no library code) did not stop the page from scrolling either (offset 152 with the overlay, 304 after it was removed and the same swipe repeated). So the simulator does not block page scroll for `catchtouchmove`; the veil, the head and the explainer carry `catchtouchmove` in the markup. The list: at large with the larger text the list has 508 px of content in 507 px, it moved 1 px and the page did not move.
Result: NOT POSSIBLE HERE (the simulator's page scroll ignores `catchtouchmove` also for a plain element, so a library defect and a simulator limit cannot be told apart; the phone is needed). No change made.
Files: none (the swipes show only a scrolled page).

## MP15 Two bars of one custom-tab-bar on two pages
Did: a scratch copy (<LOGS>/r62-ex-probe) whose `custom-tab-bar` uses the More sheet demo configuration with 7 tabs (the shipped example's custom bar has no More); both tab pages (`pages/home`, `pages/message`) shown once so that both bars exist; real tap on More, real drag of Tab B down one row, real tap on Done on the first page; then `wx.switchTab` to the second page (the switch is the host's call, not a touch); real tap on More there. Script: <LOGS>/r62-mp15.js.
Saw: before: both bars A B C + plus + D E + More. First page: after the drag the sheet listed A C B D E | F G, Restore order showed, the storage held the new order. After Done and the switch the second page's bar showed A C B + plus + D E + More at once, its sheet listed A C B D E | F G and Restore order showed there too.
Result: PASS (simulator, 7 tabs; the bar of the second page followed without a reload).
Files: more-sheet-mp15-page1-reordered-sheet.png, more-sheet-mp15-page2-same-order-sheet.png.
