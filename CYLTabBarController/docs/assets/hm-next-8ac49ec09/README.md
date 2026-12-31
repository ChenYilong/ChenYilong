# HarmonyOS whole ohosTest run on head 8ac49ec09

Branch `feat/hm-animated-item-next`, PR 899 head `8ac49ec093e2cef976b0fda953398fa2af8c692c`.
Device: x86_64 emulator, API 21, software 6.0.0.112. The run was on 31 December 2026; times are local to the test machine (UTC+13), device log times are not converted.

## Result

| Head | Whole run | Cases | Passed | Failures | Errors | Cases over 12 s |
|:---|:---|---:|---:|---:|---:|---:|
| 8ac49ec09 | 17:16:36 to 17:24:59 | 204 | 204 | 0 | 0 | 0 |

- Build: built from a clean checkout of `8ac49ec09`. The source tree of the HarmonyOS port (`CrossPlatform/harmonyos-cyltabbar`) is `b887b0e12`, the same tree as the earlier whole run on `6b538db47`. Both HAPs were written by this build (fresh modification time, checked against the build start); their hashes are in `hap-sha256.txt`.
- Failures: none, so no case was repeated.
- Slowest case: 11220 ms, ParityBatch5, "stopAnimation() posts didStop once while playing and not again". No case reached the 13 s budget, and the run wrote no "case budget exceeded" line.
- Media lookup errors in the device log buffer read after the run: 0.
- Language check, two parts, both on this head:
  - Localization check of the HarmonyOS port (every key has English text, generated locale files are up to date): exit 0, see `language-check.txt`.
  - Device check: the app was started with no language option and no language parameter was set on the device. The first page showed 75 texts, 54 with Chinese characters and none with Arabic; the option reads "简体中文". See `language-check-device.txt`, the picture `language-after-run.png` and the layout dump `language-layout.json`.

## Not covered

- The hand steps, a phone, a tablet and a screen reader.
- The installed files were not compared by hash on the device, because its shell cannot read the install folder. The hashes are those of the build output.

## Files

- `ohostest-full.log`: the raw output of the whole run (only the command header line was rewritten).
- `analyze-full.txt`: per-case summary: counts, the five slowest cases and the sum of case times.
- `run-summary.txt`: freshness check, install, device state, run and result lines. The published copy omits one line that names an internal lock tag; the original is `device-run.txt` in `raw-sha256.txt`.
- `build-summary.txt`, `hap-sha256.txt`, `hap-entries.txt`, `hap-mtime.txt`: build provenance.
- `install-app.txt`, `install-test.txt`, `uninstall-before.txt`, `device.txt`: install and device state.
- `language-check.txt`: result of the localization check.
- `language-check-device.txt`, `language-after-run.png`, `language-layout.json`: result of the device check (readings, picture, layout dump).
- `raw-sha256.txt`: the hash of each original file before private paths were replaced by words; the device log buffer is not published (too large), only its hash is listed.
- `SHA256SUMS.txt`: the hash of each published file.
