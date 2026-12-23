# PR 893, head 5ebac411a: compile-only build on Windows

Head `5ebac411aeea32d0bbd4f719a16ef91467fee2cf`, tree `ed8b55a0e7e78b4256d66c4f94381c1f2de5b158`. Only built: no emulator, no `hdc`,
no ohosTest run, no cold start, no frame. Nothing here says how the head behaves on a device.

## Result
- Four hvigor runs, all `BUILD SUCCESSFUL` (3 min 3 s, 52 s, 50 s, 54 s; the host was busy, about 90 % CPU when sampled once).
- ArkTS errors 0, ArkTS warnings 318 (251 app, 67 ohosTest), the same counts as for 2b0de7be6.
- sha256 of the three HAPs: last lines of `build-5ebac411a.log`.

## What was compiled
- `verify-extracted.py` hashed every extracted file under `CrossPlatform/harmonyos-cyltabbar` and `scripts` with
  `git hash-object --no-filters` and compared it with `git ls-tree` of the commit, before the build: 647 compared, 647 equal,
  0 different, 0 missing, 0 extra. It ran twice, the second time directly before hvigor.
- `scripts/harmonyos-build.sh` copies the module folders to a build folder, and hvigor compiles that copy. The copy was compared after
  the build: 547 files compared, 543 equal, 4 different. The 4 are `oh-package-lock.json5` files that ohpm rewrites. 3 commit files
  are not copied (`.gitignore`, `README.md`, `classifymenu.pin`). 103 files are not from the commit: 85 of the module
  CollectionViewClassifyMenu fetched at the pinned commit, 9 `BuildProfile.ets`, 6 lock files, 2 logs, and the PAG sample
  (`build-folder-extra-files-5ebac411a.txt`).
- Why 11013 files were counted for a tar of 5575 entries (the same numbers for 2b0de7be6): the commit has 5483 regular files and 92
  symlinks. This Windows host cannot create symlinks, so tar writes a copy of each target: 2 links to folders became 5440 files and
  90 links to files became 90 files. 5483 + 5440 + 90 = 11013. No symlink lies in the two folders above.

## HAPs against earlier builds
- Against 2b0de7be6 (`hap-compare-2b0de7be6-5ebac411a.txt`): in both HAPs only `ets/modules.abc` and `ets/sourceMaps.map` differ; the
  other 295 (emulator) and 296 (ohosTest) entries are equal. In the source maps only the mappings of
  `CYLAnimatedItemControllerLink.ts` and `CYLAnimatedItemDragState.ts` differ, the two files whose comment lines changed.
- Against cf3713ebc: NOT compared. Those HAPs were deleted with their build folder after the runs; only their sha256 and size are left.
  The differences of 533 bytes (emulator) and 537 bytes (ohosTest) are therefore not explained entry by entry.
- What was measured instead: the cf3713ebc archive was made without the line-ending flags, so its text files had CRLF.
  The 44 text files that go into the HAP unchanged would grow by 576 bytes with CRLF (`crlf-test-*.txt`; every entry is stored, not
  compressed, without padding). That is near 533 and 537, but not equal: 43 and 39 bytes remain open. So CRLF is a likely part of the
  cause, not a proven one. A rebuild of cf3713ebc with the old command would show it if it gives the old sha256; it had not been done
  when this file was written.

## Files
`build-head-v2.sh` (two steps, `prepare` and `build`), `tree-from-tar.py`, `verify-extracted.py`, `staged-groups.py`, `hap-compare.py`,
`sourcemap-diff.py`, `crlf-test.py`; the complete hvigor logs `build-hvigor-all-5ebac411a.log` (three runs) and
`build-hvigor-ohosTest-5ebac411a.log`; `SHA256SUMS-5ebac411a.txt`. Names and local paths are replaced by words in angle brackets,
the at sign by (at), and one hvigor task name has a hyphen after "Cache".
