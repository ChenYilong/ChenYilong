# Tab switch delay, Android and HarmonyOS (item 179, 2026-12-31)

Builds: master 6f6b2e6b6 and PR 960 47a0a1694 (fix/demo-tag-list-first-load). Release builds (HarmonyOS module.json: debug false, buildMode release); no build error on either.
Times are ms, median (range), 5 runs unless n is given. Measured from traces (atrace / hitrace), not from a screen recording.
Android: emulator, Android 17 (API 37), AVD Medium_Phone, host GPU; the three animator scales were 1.
HarmonyOS: emulator, OpenHarmony 6.0.1.112, x86_64; animator setting not checked.
The two emulators differ, so do not compare platforms' absolute times closely. Other sessions used the same PC.

Start of a tap = UP event delivered to the app. Start of a cold start = first main-thread trace slice of the process.
"Frame" (Android) = end of the first main-thread frame that measured or laid out. "Drawn" (Android) = end of the RenderThread DrawFrame.
No later content frame followed on Android (only draw frames of about 1 to 6 ms).
"Complete" (HarmonyOS) = end of the run of main-thread frames of 20 ms or more, at most 150 ms apart, extended to the frame
that builds the last tag cell. The first frame is not the end there: on master the tags are built in later frames.

## 1. First visit of each tab (app restarted before each run)

### Android

| Measure | master | PR 960 |
|---|---|---|
| Cold start, tab 1: frame | 786 (712-837) | 483 (441-724) |
| Cold start: main-thread CPU to that frame | 360 (348-412) | 239 (205-278) |
| Cold start: am start TotalTime | 810 (741-859) | 502 (460-748) |
| Tabs 2-4 first visit: frame (n=15) | 79 (66-103) | 29 (18-37) |
| Tabs 2-4 first visit: drawn | 123 (112-157) | 42 (29-49) |
| Tabs 2-4 first visit: main-thread CPU | 66 (56-86) | 18 (15-21) |
| Tab 2 / 3 / 4 frame | 74 / 79 / 81 | 27 / 32 / 32 |

The cold start "settled" time (1848 master, 1723 PR 960) is set by the first-tab cover, added 1.5 s after launch.

### HarmonyOS

| Measure | master | PR 960 |
|---|---|---|
| Cold start, tab 1: complete | 2652 (2252-3886) | 1627 (1548-1805), n=4 |
| Cold start: main-thread CPU to complete | 2017 (1750-2668) | 1115 (999-1151), n=4 |
| Tabs 2-4 first visit: complete | 983 (764-1719), n=15 | 421 (384-605), n=12 |
| Tabs 2-4 first visit: main-thread CPU | 820 (624-1176) | 330 (306-475) |
| Tab 2 / 3 / 4 complete | 1048 / 829 / 947 | 419 / 406 / 544 |
| Tabs 2-4 first visit: last tag cell built at | 880 | 393 |
| Cold start: last tag cell built at | 2408 | 1542, n=4 |

PR 960 has 4 HarmonyOS runs: C: fell below the 12 GiB floor before run 5.
One master trace (run 1, tab 3) lost the end events of one frame; its "complete" (804) is the end of the
continuous main-thread activity after the last tag cell, with main-thread CPU flat after that.

### Main-thread work in the first-visit window, Android (median self time, ms)

| | master | PR 960 |
|---|---|---|
| Build rows and tags | setupListItem 42 (tag cells are created in the list header's first measure) | setupListItem 10 |
| Record the draw | View draw 18 | 5 |
| Native measure slices | under 1 | under 1 |

Cold start, master: traversal 296, activity create 72.

### Main-thread work from tap to complete, HarmonyOS (median self time, ms)

| Trace slice group | Tabs master | Tabs PR 960 | Cold master | Cold PR 960 |
|---|---|---|---|---|
| ExecuteJS (ArkTS: tag list model and components) | 428 | 188 | 725 | 324 |
| Custom component build | 180 | 52 | 284 | 124 |
| ExecuteRerender | 135 | 65 | 134 | 43 |
| Resource / bundle manager IPC | 55 | 59 | 327 | 300 |
| JS module load | - | - | 252 | 222 |
| Measure | 13 | 5 | - | - |
| Draw / paint | 7 / 6 | 2 / 2 | - | - |

A dash means the number was not extracted.

File reads: Android reads 12 assets at launch (cyl_tabbar_configuration.json, three
CYLConfigurationDemo.bundle/*.lproj/ConfigurationDemo.strings, four system drawables, post_normal and post_highlight
image sets), the same in both builds, plus the first-tab cover images 1.5 s later. No asset read on any tab tap.
HarmonyOS reads raw files from the HAP at launch (13 slices on master run 1; the trace does not name them) and none on a tab tap.
Database: no database slice on either platform.

Text measuring is not a separate slice in these traces, so its share inside setupListItem / ExecuteJS is not known (not separately visible).
No blur or glass slice showed on the main thread; Android's RenderThread spends about 2 ms per frame on the glass layer.

## 2. Second visit of the same tab

| Measure | Android master | Android PR 960 | HarmonyOS master | HarmonyOS PR 960 (n=12) |
|---|---|---|---|---|
| First frame (tabs 2-4, n=15) | 17 (14-30) | 12 (5-23) | 108 (60-229) | 96 (57-124) |
| Drawn | 58 (47-82) | 21 (14-31) | not measured | not measured |
| Main-thread CPU | 8 (7-12) | 4 (3-7) | 34 (29-65) | 34 (27-51) |

On HarmonyOS a second visit measures nothing, so its "frame" is the first UI frame after the tap. Some repeat traces have
a second frame of about 110 ms roughly 0.8 s later (seen on one master run); it was not examined.

HarmonyOS IPC on every tap: each tap, repeats included, makes about 30 calls each of CreateModuleContext,
GetBundleInfoForSelf and GetTargetOverlayModuleInfo. Resource / bundle manager self time on a repeat tap is a median 58 ms
(30-171) on master and 63 ms (32-86) on PR 960, more than the 34 ms of main-thread CPU, so the thread waits on IPC.
The caller was not identified (a createModuleContext search found only test code); the code-path reading should check it.
The return to tab 1 was not measured.

## 3. What happens to the old and new pages

Android: all tab fragments are added at once and then only shown or hidden
(Example-Android/cyltabbar/src/main/kotlin/com/cyl/tabbar/CYLTabBarController.kt:297-312). A hidden page has a view but
is not laid out until first shown (view dump: size 0x0, no children). Views are destroyed only on a memory warning
(:1423-1434). A second visit does not build tags again.

HarmonyOS: a page is built on first selection, then kept and only hidden
(CrossPlatform/harmonyos-cyltabbar/cyltabbar/src/main/ets/CYLTabBarController.ets:584, :1321, :2279-2287).
It is dropped only on a memory warning (:1074-1075).

## 4. Tag views alive on the first tab

Android: the tag list is one ListView header as tall as its content
(Example-Android/demokit/src/main/kotlin/com/cyl/tabbar/demo/DemoList.kt:106, addHeaderView), so the tag list's cell
recycler (CYLTagListView.kt, about line 2402, CollectionViewClassifyMenu at 3d09f5c7d6f3, made to keep only cells near the
screen) keeps every shown tag attached.
master: 39 tag cells and 18 fold buttons (670 views, list 5828 px). PR 960: 36 cells on tab 1 (4148 px) but 16 on tab 2
(1943 px). So on tab 1 PR 960 loads nearly everything anyway. Likely cause, not proven: fillPage (DemoList.kt:148-151 on
47a0a1694) checks 100 ms after reload and loads more before the first page is laid out; the PR 960 cold start also has one
more layout frame (4, master 3).

HarmonyOS: not virtualized. The list is a Scroll with a plain ForEach over all items, not LazyForEach
(CYLTagListView.ets:1358 and :1479, CollectionViewClassifyMenu at 3d09f5c7d6f3, the pin in
CrossPlatform/harmonyos-cyltabbar/classifymenu.pin). Tag cells built (trace count, median): tab 1 at launch 58 on master,
20 on PR 960; first visit of tab 2 / 3 / 4, 68 / 57 / 59 on master, 20 each on PR 960. A layout dump lists only about 17
of them (the on-screen ones).

PR 960 load-more when scrolling to the end was not tested on either platform. The first install on the Android emulator
failed with INSTALL_FAILED_UPDATE_INCOMPATIBLE because an older demo with another signature was installed; that is the
environment, not PR 960.

## Answer

iOS reference numbers (554 / 365 / 200 ms main thread per switch) were not measured here and come from another machine.
Android is not slow on tab switches on this emulator (first visit 79 ms, later 17 ms); its cost is at cold start.
HarmonyOS is slow on the first visit (tab about 1.0 s, cold start 2.65 s on master), mostly ArkTS work building tags for
every section, the same shape as the iOS cause described in PR 960's note (a tag list as tall as its content builds every
section at once). PR 960 brings it to 421 ms and 1.63 s. A later visit gets its first frame in about 0.1 s, a good part of
it IPC waiting (section 2).

## Method notes and limits

- Each run: install, ahead-of-time compile (Android), force-stop, start, wait 6-8 s, start trace, inject one tap, stop.
- Test builds use applicationId / bundleName suffix .m179 (Android APK signed with a throwaway key), so the installed
  demo apps were not replaced. The .m179 apps are still installed on both emulators.
- Debug builds were used only for the Android view dumps, not for timing.
- Per-run numbers: android-results.csv and harmonyos-results.csv (master here; PR 960 under the same names in
  ../tab-switch-47a0a1694/). In the HarmonyOS file use complete_ms,
  main_cpu_to_complete_ms and tag_cells_built for first visits; its settled_ms and first_frame_ms count only measure /
  layout frames and end too early on master. Raw traces are not published (they list system processes).
- Not run: Flutter, React Native, WeChat Mini Program (stopped at the C: floor), physical devices, screen recording,
  debug-build timings, PR 960 HarmonyOS run 5.

## Update 1 January 2027: PR 960 head moved; PR 960 numbers above need a re-run

- The PR 960 numbers above were taken on head 47a0a1694. At that head the demo pages stopped at 5 tag sections: Android tab 2, and HarmonyOS tabs 1 and 2 (per the PR thread; tabs 3 and 4 were not tested there). Those pages built fewer sections than master, so the lower PR 960 times partly reflect less work. Do not read them as the gain of the text-measuring change.
- The PR head is now a77d4a99e, five commits after 47a0a1694. The fixes for the stop-at-5 pages are in it: Android checks the page fill again when the list is laid out, and HarmonyOS keeps one state per page and applies the longer list. These commits have not been timed here.
- Text-measuring fixes in the tag list library, CollectionViewClassifyMenu pull request 119, as reported on the PR thread and not re-run here: Android commit c3fe8017 (library unit tests: 397 run, 0 failures, local run on that side); HarmonyOS commit 281f386f (library and demo build on macOS; unit tests not checked). Not timed.
- Numbers posted on the PR thread that this report did not produce: PR 960 HarmonyOS with five cold-start runs (1665 ms), and return to tab 1 (median of five: Android 18 ms on master and 20 ms on PR 960; HarmonyOS 77 ms and 91 ms). The traces are not published; they are not verified here.
- Not run: Flutter, React Native, WeChat Mini Program, and a device run of head a77d4a99e on Android or HarmonyOS. Device runs wait for free space on C: above the 15 GiB floor (C: was 11.18 GiB at the last read).
- Correction: the 804 ms master HarmonyOS trace is run 1, tab 3 (an earlier version of this report said run 3).
