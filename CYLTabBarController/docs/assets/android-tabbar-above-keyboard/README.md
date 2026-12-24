# The tab bar must not stand above the keyboard (24 Dec 2026)

Library base: `fd786fa599306a189feabefa331ecdbc47c9c9ad`. Fix: local commits, not pushed yet when this page was written. Own runs, not independent.

## Android

Emulator, API 34, x86_64, 1080x2400, density 420, build variant debug. Page: "Bottom search bar" of the CYLSearchViewController example, the same
example source (`aa6e4af0`) with the library before and after the fix. A tap on the field opens the keyboard; its top edge is at 1517 px.

![Before and after](android-api34-search-before-after.png)

| Style | Library | Tab bar with the keyboard up | Search field | Result |
|:--|:--|:--|:--|:--|
| Flat Design | base | 1349 to 1517 px, over the field, on top of the keyboard | 1380 to 1496 px, covered by the bar | FAIL |
| Flat Design | with the fix | not drawn | 1380 to 1496 px, visible, just above the keyboard | PASS |
| Liquid Glass | base | 1318 to 1517 px, over the field, on top of the keyboard | 1380 to 1496 px, covered by the bar | FAIL |
| Liquid Glass | with the fix | not drawn | 1380 to 1496 px, visible, just above the keyboard | PASS |

After the keyboard is closed the bar and the field are at the same place with both library versions (`…-after.png`).

`before-api34-flatdesign-*.png`: the first capture of the fault, with an older version of the example.

## HarmonyOS

Base only, before the fix: `harmonyos-keyboard-tab-bar-*.png`.
