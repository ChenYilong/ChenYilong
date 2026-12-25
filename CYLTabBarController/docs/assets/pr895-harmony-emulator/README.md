# PR 895: HarmonyOS, symmetric PlusButton, More sheet and long press card (25 Dec 2026)

HarmonyOS emulator, Mate 70 Pro, HarmonyOS 6 (API 21), debug build. Example app, page "Symmetric PlusButton", five tabs and a PlusButton.
The last build tested is `e127c4fde`; its folder `CrossPlatform/harmonyos-cyltabbar` (tree `293bac445`) is the same in the pushed commit `87e8259aa`.
Own runs, not independent. The pictures are half size.

## Device cases at the last build

One run of four classes: 63 of 63 passed.

| Class | Passed |
|:--|:--|
| CYLPlusButtonTitleBadgeAnchor | 2 of 2 |
| CYLTabSlotWidths | 3 of 3 |
| PlusSymmetry | 40 of 40 |
| CYLKeyboardTabBar | 18 of 18 |

The run before it, on the same build, passed 59 of 63. Four keyboard cases found too few pictures of the moving page: another job used the whole
computer at that time, and the cases took 12 s instead of 8 s. The build before (`435b6a962`) passed 62 of 63: the case that drags a row of the sheet read
the place of a tab in the moment in which the bar took the new order. The test reads it safely now; the app was not changed for it.

Node tests: library 131 of 131, example app 25 of 25.

## Pictures

| Pictures | Build |
|:--|:--|
| `glass-1` to `glass-3` | `abb63a3ef`. The builds after it changed when the card closes, the clear part over a minimized bar, and the choice of a row that needs a login |
| `dark-glass-1` to `dark-glass-3` | `6fd70ff3f`, before the card read only its own bar |
| `glass-4`, `classic-*`, `flat-*`, `arabic-*` | `c371607b8`, an earlier build of 24 Dec |

`1-rest` is the bar with nothing open. `card-of-a-tab` is the long press on the first tab, `card-of-more` the long press on "More", and `more-sheet` a
tap on "More". The page is dimmed while a card is open; the bar and the PlusButton stay clear.

In `dark-glass-*` two icons that are not selected are hard to see: the example's icons are black pictures. Tab icons in Dark Mode are fixed separately in
the draft pull request 898.

## Not verified

- API 12 to 20 and a phone
- a screen reader
- an app that uses `Navigation`
- a card that is open while the Liquid Glass bar shrinks or grows: Node tests only
- a badge in a right-to-left bar stands 33 vp from its tab instead of 15 vp. This is older than this pull request
