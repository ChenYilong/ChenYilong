# Android: a selected PlusButton shows its selected image in every style (25 Dec 2026)

Emulator, Android 14 (API 34), x86_64, build variant debug, Windows 11. Library with the fix: commit "show selected plus images on Android Liquid Glass" on the branch of
pull request 895; before: the same branch without it. Own runs, not independent.

In every picture the upper row is before, the lower row is with the fix; from left to right: another tab selected, the PlusButton
selected, back on the other tab. The two PAG pictures show the library with the fix only.

| Picture | Icon changes before | Icon changes with the fix |
|:--|:--|:--|
| `main-System.png`, `main-Default.png`, `main-FlatDesign.png`, `main-LiquidGlass.png` | yes | yes |
| `symmetric-Default.png`, `symmetric-LiquidGlass.png` | yes | yes |
| `centred-LiquidGlass.png` | yes | yes |
| `large-LiquidGlass.png` | no | yes |
| `late-LiquidGlass.png` | no | yes |
| `issue202-LiquidGlass.png` | no | yes |
| `rive-Default.png`, `rive-LiquidGlass.png` | no | yes |
| `pag-Default.png`, `pag-LiquidGlass.png` | not taken | the title "Menu" is white while selected |

Read this with the pictures: where the icon did not change before, the demo page had no selected image; the demos have one now. The
fault in the library itself was a selected image set on the button or by a configuration on Liquid Glass (the way React Native and
Flutter set it). The unit tests show it: 8 of the 9 new tests fail with the library before the fix, all pass with it; the ninth is a
guard for a drawable that has its own selected state.

Not run on an emulator or a phone: the React Native and Flutter examples, a skin loaded from the network, a phone.
