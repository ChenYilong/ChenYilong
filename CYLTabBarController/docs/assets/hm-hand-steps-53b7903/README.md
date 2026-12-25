# HarmonyOS hand steps on the emulator: head 53b79032b and old state fd786fa59

Device: Mate 70 Pro emulator, API 21, x86_64, debug build, screen 1316 x 2832. Pictures come from `snapshot_display`; the clock in the status bar is the emulator's. Own runs, not independent.

Commits and HAPs (sha256):

| State | HAP | sha256 |
|:---|:---|:---|
| head 53b79032b | app, emulator | fb4eaa1845a5d854445fa9dbcb8e75134d9f122288a6dc6fd7770c05f3b2bac2 |
| head 53b79032b | test, ohosTest | e1286a15f5118a4aca76a6abf656d08597cc115e7897f0e2f853f7782b581b48 |
| old fd786fa59 | app, emulator | 2d785589db12630a651e230bf3ad2d68f20c92d7c66379335a418cb716405987 |
| old fd786fa59 | test, ohosTest | 80a3255d60566fc9f2e520d6937b448250d4f1ca867e5751f646aa3e3eb09eee |

Scratch build for steps 8n, d and e2 (head plus the changes in `scratch.diff`: a test page, the 11-section fixture, and the demo's first-tab cover line left out): app 9d1c24c7c83f804ae6b75e5e04c3e5cf7cb2d9d4bba1029cc7ec6455b423c682, test 15732e8c5c26f057a01b73a504e57ea9c302b1022a23ced1c1211503a6eca6bc.

Words used: **passed**, **looks right** (judged from pictures), **not possible here** (reason given). The script's own mark (FAIL or LOOK) was wrong for f, c, g, e, e2, a, b, 11 and pp25: every one came from a wrong check in the script, not from the app (page below the first screen, a colour that needs 200 ms, a swap of the still image for the engine picture counted as a play, a rectangle check, a launch extra the page does not read, a wrong anchor). The second judgement is the result below; the first lines are in `raw/results-53b7903-hold1.md`.

| Step | What was checked | Result | Picture / log |
|:---|:---|:---|:---|
| 8 | 360-tag list lays out within 8 s (instrumented test) | passed (2.5 s) | logs/step8-positive.log |
| 8n | same test, fixture cut to 11 sections, must fail (scratch build) | passed (it fails) | logs/step8-negative.log |
| 9 = d | tag list in edit mode, en and ar: rename icon and delete icon each act once (each counter goes up once, never twice) | passed | pictures/d-tag-list-edit-mode.png |
| 10 | gallery pictures Arabic, zh-Hans, zh-Hant page, liquid badges (blue "1") | looks right | pictures/sec10-gallery-ar-zh.png |
| 11 | remote config skin page, dark: default skin; Valentine's Day (launch extras) | passed (default colours measured, Valentine differs and the page reports it); looks right (own pink colours, light plate in dark mode, issue 54) | pictures/sec11-remote-config-skin-dark.png. In the default skin the unselected tab icons are hardly visible on the dark bar: known, repaired in the dark mode work for pull request 898, not on this head |
| parity 2 | page at rest, en and ar, old vs head | looks right. Differs: head adds the "first read" readouts, a "Slow" item and a plain-countdown button row | pictures/pp2-en-before-after.png, pp2-ar-before-after.png |
| SVGA cold start | classic bar, SVGA Home tab, 3 cold starts (sheet = start 1) | looks right: old shows two in-between frames (pale, blue house) before the final frame; head shows only the final frame (as expected) | pictures/psvga-old-coldstart1.png, psvga-head-coldstart1.png |
| a | cyl-pp-c-text: two stops (item, accessory), never the icon picture | not possible here: no screen reader can be driven through hdc; the layout tree has exactly two clickable stops, the icon is an Image with no stop | pictures/a-corner-text-item.png |
| b | cyl-pp-c-hidden: tap on the accessory gives "accessory 1, item 0" | passed (tap); spoken order and label "corner of the hidden icon": not possible here (no screen reader; no dump option shows accessibility text) | pictures/b-hidden-corner-tap.png |
| c | "Drag: not enabled", press and scroll the page: does the orange stay? | passed: it stays, in every picture from 194 ms on (the first, at 19 ms, has no colour yet) while the page moved 1304 px | pictures/c-drag-not-enabled-scroll.png |
| d | = 9 above | passed | see 9 |
| e (head, with the demo's cover) | first tab at cold start, flat / glass / default | not possible here: in every style the demo swaps the first tab for its cover 1.5 s after the page opens | pictures/e-head-flat.png, e-head-glass.png, e-head-default.png |
| e2 (head, cover line left out) | same, without the cover | looks right: flat draws the icon step by step then rests (plays once); glass and default show the finished icon at once (no play) | pictures/e2-head-without-cover-flat.png, -glass.png, -default.png |
| e (old state) | same on fd786fa59 | default: looks right (icon partly drawn at 1990 ms after start = plays). flat and glass: not possible here (the cover hides the icon first, same as on the head) | pictures/e-old-default.png, e-old-flat.png, e-old-glass.png |
| f | drag 40 vp or more, HOME with the finger down: cancelled true, item back | passed (endWithCancel 124 vp, cancelled true, item in its place) | pictures/f-drag-then-home.png |
| g | engine stack: "Restart" draws once; "Restart, stop" halts | passed (Restart: drawn in about 1 s, then still, complete); Restart, stop: looks right, see the question below | pictures/g-engine-Restart.png, g-engine-Restart-stop.png |
| parity 2 to 5 | page at rest, old vs head | looks right, no visible difference in layout (old needs 4 screens, head 3, only because the animated "hold" icon text changed the page signature) | pictures/pp25-before-after.png |
| parity 3 | page at rest, en and ar | looks right. Differs: head adds an item "T0" in the iconHidden row, new Edges numbers (28/42/140/70 for 42/56/154/84), and about 7 more screens (alignment, insets, accessories, corner part); old ends after 2 | pictures/pp3-en-before-after.png, pp3-ar-before-after.png |
| parity 4 | page at rest | looks right. Differs: head adds readout parts (taps, longs, accessory) and the sections P4 Gestures, Get code, P4 Midoff, SwitchOn, SwitchOff | pictures/pp4-before-after.png |
| parity 5 | page at rest | looks right. Differs: head adds the "playback probes" button rows; animated icons differ only by moment | pictures/pp5-before-after.png |
| gallery badges | five scenes with a badge | looks right. Differs: Liquid Glass scene, badge "1" on Photo is red on old, blue on head; the other four: no visible difference | pictures/pgal-before-after.png |
| tab bar demo start | cold start 1 of 3, default style | looks right: no visible difference (still house, then the cover 1.5 s later; the engine icon is seen for one frame on head only) | pictures/ptab-old-coldstart1.png, ptab-head-coldstart1.png |

**Question, answered:** "Restart, stop" goes back to the resting first frame (0.1 % from the picture at rest) after about 0.4 s of drawing, and does not stand still in the middle of the pass. Answered on 25 Dec: this is meant, `stopAnimation()` goes back to `animationRestingProgress` (0 on this page), as on iOS.

Points of the Mac's list (as sent to me): section 8 and its negative run = steps 8, 8n; section 9 = d; sections 10 and 11 = steps 10 and 11; parity batch 2 and the SVGA cold start = the rows above; hand steps a to g = a, b, c, d, e (e2), f, g. No step: the plain countdown `cyl-p2-plain-cd-item` (own test page PlainCountdown, not driven); the spoken order and labels of a and b; a before picture of the parity 3 corner part (not on the old state).

Contact sheets show the time since `aa start` (or since the tap) under each frame. Single pictures are at half size. `raw/` holds the script's own result files, `logs/` the test logs and the step f shell output, `scratch.diff` the scratch changes. Check with `SHA256SUMS.txt`.
