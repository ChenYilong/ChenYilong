# Android series: device steps for one emulator run

Head: b082794f3 (branch feat/plusbutton-android-review, on PR 895 head f6effd38a). Nothing below has run on an emulator or a phone.

## Setup

- `cd Example-Android && gradle :app:installDebug`, package `com.cyl.tabbar.demo`, launcher `.MainActivity`.
- Page under test: third tab "Discover", section "Symmetric PlusButton", row "keepsTabBarItemsSymmetric".
- On it: tap "Add a tab" (`symmetry-tabs-plus`) three times, so the summary (`symmetry-summary`) says "Tabs: 8". Keep
  "Symmetric: on" (`symmetry-switch`) and "PlusButton page: on" (`symmetry-page`). Do this again after every relaunch or rotation:
  the page starts with 5 tabs.
- Tab names: Home, Message, Discover, Me, Home 5, Message 6, Discover 7, Me 8. Stored order key: `cyl.tabOrder.symmetryDemo`.
- Finding things: sheet rows by content description ("Home, Pinned", "Message", …); sheet buttons "Restore order" and "OK" by
  text; the card by resource id `cyl.tabCard.card`, its rows by text ("Row 1", "New item", or the tab name); tabs and "More" by
  their spoken label. The grip has no id or label: it is the 56 dp at the trailing end of a movable row.
- Record: a screenshot per step, `adb logcat` for crashes, and `uiautomator dump` for A2 and A10.

## A. Layout, sheet, order

| No. | Do | Must be seen | Covers |
|:---|:---|:---|:---|
| A1 | Open the page with 5, then 8 tabs; switch the style with the action bar item (classic, Flat Design, Liquid Glass) | the PlusButton is in the middle, the same number of items on both sides, "More" last; the page starts below the action bar (note the API level: only API 37 was measured) | symmetry layout, page inset |
| A2 | 8 tabs: tap "More" | one sheet, half height, over the bar; selection unchanged; title, explainer, "Home, Pinned" first without a grip, the divider "Not in the bar", no "Restore order" | M1 |
| A3 | Drag the header up, then down, then down again | large height, medium height, gone | detents |
| A4 | Tap "More": drag the grip of "Me 8" above "Message"; then try to drag a row above "Home" | rows make room, the list scrolls at its edges, the drop lands; nothing goes above "Home"; "Restore order" appears | M4 |
| A5 | Put a second finger on another grip while dragging | nothing else moves | one-finger rule |
| A6 | Tap "OK" | the bar shows the new order, the selected tab is the same one, no flash | M6 |
| A7 | Tap "More", tap a folded row | the sheet closes, that tab is selected, "More" looks selected | row choice |
| A8 | Select a tab that will fold, open the sheet, drag it under the divider, "OK" | it stays selected, "More" looks selected | M6 |
| A9 | `adb shell am force-stop com.cyl.tabbar.demo`, open the page, 8 tabs | the stored order | M12 |
| A10 | Sheet: "Restore order", "OK"; force-stop, open again | the app's order, both times | restore |
| A11 | Open the sheet; Back; again, tap the dimmed part; again, "OK" | each closes and keeps the moves | close paths |
| A12 | Open the sheet; Home key; return | the sheet is still there (only the card closes in the background) | M14 |
| A13 | Open the sheet; `adb shell settings put system accelerometer_rotation 0; adb shell settings put system user_rotation 1` | the sheet closes, no crash | M10 |
| A14 | "Symmetric: off", tap "More" | the previous release's "More" page, no sheet | M13 |
| A15 | Reorder, "OK", then "Symmetric: off", then "on" | off: the app's order; on: the stored order again | order without "More" |
| A16 | Tap the PlusButton (its page shows), tap "More", reorder, "OK" | the PlusButton page stays, no tab page under or over it | reorder under the page |
| A17 | On the PlusButton page open the sheet and tap the row of the tab selected before | that tab's page shows | row choice |
| A18 | 8 tabs, medium height, scrolled list: press the grip of the last visible row without moving, lift | nothing moves, no "Restore order" | still press |

## B. Long-press card

| No. | Do | Must be seen | Covers |
|:---|:---|:---|:---|
| B1 | Long press each of the first three tabs (`input swipe x y x y 700`), lift | the card above the pressed tab, the veil with the bar sharp; 1, 2 (dot on "Row 1") and 5 rows; nothing selected on lift | D3, D1 |
| B2 | Long press the PlusButton | the same card, "Row 1" and "New item" | D4 |
| B3 | Long press "More", lift; then tap one of its rows | the folded tabs, no sheet, "More" looks selected while open; the row selects that tab | D13, D18 |
| B4 | With a card open tap, one at a time (reopen between): another tab, the current tab, the PlusButton, "More", the veil, Back, rotation, Home | each only closes; nothing is selected; no look is left | D8 |
| B5 | Tap the card's padding above the first row; a row | padding: nothing; row: card goes, summary shows the row's title | D15 |
| B6 | `adb shell screenrecord` while opening and closing | 200 ms in from the near corner, 150 ms fade out | D17 |
| B7 | On the demo app's own bar (no rows supplied), long press a tab, then the PlusButton, then slide after a hold on a tab | no card; the PlusButton hold ends as a click; the slide still swipes where swiping is on | D2, previous behaviour |
| B8 | Hold a tab with one finger, tap "More" with another within half a second | the sheet, no card over it | two fingers |
| B9 | Long press "More", move the finger a little, lift | the card stays | drift |

## C. Looks and accessibility

| No. | Do | Must be seen | Covers |
|:---|:---|:---|:---|
| C1 | `adb shell cmd uimode night yes`, then `no`: open the sheet and the card | dark and light colors; an open one closes on the change | M8, D9, D16 |
| C2 | `adb shell settings put system font_scale 2.0`: sheet and card | rows grow, nothing clipped, the list scrolls | M8, D12 |
| C3 | Developer options, force right to left: sheet and card | grips and markers on the left, content mirrored | M8, D10 |
| C4 | Animations off (`settings put global animator_duration_scale 0`): card | fade only, no scale | D12 |
| C5 | TalkBack: open the sheet, focus "Message", actions menu | "Move down" only for the first movable row, both in the middle, "Move up" only for the last, none on the pinned one; after a move the focus is on the moved row; the dismiss gesture ends the sheet | M5 |
| C6 | TalkBack: open a card | focus on the first row, announced as a menu; dismiss closes it | D12 |
| C7 | TalkBack: move a row down past the visible part of the list, then close the sheet | the row stays visible and focused; after closing the focus is on "More" | focus |
| C8 | `adb shell input keyevent` (or a keyboard): focus "More", Enter, then arrow keys; also arrows in a card opened by touch | rows take the focus, Enter chooses | keys |
| C9 | Language German, 8 tabs, move a row | "Restore order" does not overlap the title | header |

Put font scale, night mode, rotation, right to left, language and animation scale back afterwards. C5 to C7 need the Android
Accessibility Suite on the image; without it they stay unverified.

## Not covered by this run

- The sheet closing the page's keyboard: the demo page has no text field.
- The default order key in a minified build: the demo sets its own key.

- M15 and the dot on "More": the demo page sets no badge. Unit tests only; a badge control in the demo would be needed.
- M7 (tabs reloaded while the sheet is open) and the close on a `CYLLocalization.language` change: the demo has no control that
  can be reached under the sheet. Unit tests only.
- M2, M3, M11: React Native and Flutter hosts and an app with its own delegate object are not in this app.
- M9: a tablet or split screen needs a second image.
