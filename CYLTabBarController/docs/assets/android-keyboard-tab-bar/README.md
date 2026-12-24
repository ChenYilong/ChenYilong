# Android: the tab bar stays under the keyboard (24 and 25 Dec 2026)

Emulator, Android 14 (API 34), x86_64, build variant debug, Windows 11. Page: "Bottom search bar" of the CYLSearchViewController
example. Before: CYLTabBarController `fd786fa599306a189feabefa331ecdbc47c9c9ad`. After: the fix, commits `35b8b1c69`, `d18900eeb` and
`033259896` on the branch of pull request 898; the pictures were taken with the same Android sources before they were moved onto that
branch. Own runs, not independent.

## Portrait, 1080x2400

Example source `aa6e4af0`, taken on 24 Dec with an earlier state of the fix. The keyboard's top edge is at 1517 px.

![Before and after](android-api34-search-before-after.png)

| Style | Library | Tab bar with the keyboard up | Search field | Result |
|:--|:--|:--|:--|:--|
| Flat Design | before | 1349 to 1517 px, on top of the keyboard | 1380 to 1496 px, covered by the bar | FAIL |
| Flat Design | after | not drawn | 1380 to 1496 px, visible, just above the keyboard | PASS |
| Liquid Glass | before | 1318 to 1517 px, on top of the keyboard | 1380 to 1496 px, covered by the bar | FAIL |
| Liquid Glass | after | not drawn | 1380 to 1496 px, visible, just above the keyboard | PASS |

After the keyboard is closed the bar and the field are at the same place with both libraries (`...-after.png`).

## Landscape, 2400x1080, three-button navigation

Example source `cdb9ee1b`, taken on 25 Dec with the final fix. The keyboard does not fill the screen (the field asks for no extract
view). Top of the keyboard 520 px, bottom of the title bar 231 px, field 116 px (44 dp).

![Landscape before and after](android-api34-search-landscape-before-after.png)

| Style | Library | Tab bar with the keyboard up | Search field | Result |
|:--|:--|:--|:--|:--|
| Flat Design | before | 289 to 457 px, drawn and read | 100 of 116 px show | FAIL |
| Flat Design | after | not drawn, not read | whole, 21 px above the keyboard, focused, takes text | PASS |
| Liquid Glass | before | 258 to 457 px, drawn and read | 69 of 116 px show | FAIL |
| Liquid Glass | after | not drawn, not read | whole, 21 px above the keyboard, focused, takes text | PASS |

## Keyboard page of the CYLTabBarController demo

Seven scenes (resize, unspecified and pan, each edge to edge and not, and one with a plus button) on API 29, 30, 34 and 37, debug, on
25 Dec with the final fix: the bar is never drawn over the keyboard, and after closing every scene is as it was before. Two recordings
of the closing on API 34, in a container that follows the keyboard, show no frame with the bar out of its place. An empty strip as high
as the bar stays above the keyboard in the Default style, edge to edge, on API 30 and later, and for a floating bar in a resized window
on API 29.

## Not run

A phone, a floating keyboard, `RecyclerView`, API 23 to 28 on an emulator, `adjustNothing` below API 30, and the React Native and
Flutter examples.

## The empty strip above the keyboard (25 Dec 2026, PR 898)

`android-api34-demo-strip-before-after.png`: the keyboard page of the demo app, System style, edge to edge, `adjustResize`, with AppCompat's
action bar layout. Emulator, Android 14 (API 34), debug build. Upper row `b7791ed7e`, lower row with commit `74ec5717a`; from left to right: at
rest, keyboard up, keyboard closed again. Between the end of the page and the top of the keyboard there were 168 px, now 0 px. FlatDesign had 0 px
before and after. Own run, not independent; not run on a phone.
