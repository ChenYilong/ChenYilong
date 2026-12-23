#!/usr/bin/env bash
# usage: build-head-v2.sh prepare <full sha> <reference sha> | build-head-v2.sh build <lock tag> <full sha>
# prepare: archive, tree check, extraction, blob check of the extracted files. No lock needed, nothing is built.
# build:   needs the heavy lock <lock tag>; compile only (no emulator, no hdc, no ohosTest run); blob check of the copy that hvigor compiled.
# Every identity line is read from the archive, from the files on disk or from git, none is typed by hand.
main() {
  local STEP=$1; shift
  O=<LOGS>/r39; REPO="<CLOUD>/CYLTabBarController"
  if [ "$STEP" = prepare ]; then SHA=$1; REF=$2; else TAG=$1; SHA=$2; fi
  S=${SHA:0:9}; SRC=<SRC>/g39-$S; B=<OUT>/b-r39-$S; OUT=$O/build-$S.out; HM=CrossPlatform/harmonyos-cyltabbar
  log() { echo "$(at)" >> "$OUT"; }
  V() { py -3 -X utf8 "$O/verify-extracted.py" "$(at)" >> "$OUT" 2>&1; }
  if [ "$STEP" = prepare ]; then
    [ -e "$SRC" ] && { echo "exists: $SRC"; return 3; }
    mkdir -p "$SRC"; : > "$OUT"
    log "prepare start: $(date -Iseconds)"
    log "host: $(uname -s), $(git --version)"
    log "archived commit (git rev-parse): $(git -C "$REPO" rev-parse "$SHA^{commit}")"
    git -C "$REPO" -c core.autocrlf=false -c core.eol=lf archive --format=tar "$SHA" > "$O/archive-$S.tar" || { log "archive failed"; return 1; }
    log "archive (git -c core.autocrlf=false -c core.eol=lf archive --format=tar): sha256 $(sha256sum "$O/archive-$S.tar" | cut -d' ' -f1), $(stat -c %s "$O/archive-$S.tar") bytes"
    log "commit id stored in the tar header (git get-tar-commit-id): $(git get-tar-commit-id < "$O/archive-$S.tar")"
    log "tree check of the archive (tree-from-tar.py, reads the tar file itself):"
    py -3 -X utf8 "$O/tree-from-tar.py" "$O/archive-$S.tar" "$O/tree-tar-$S.git" "$REPO" "$SHA" >> "$OUT" 2>&1
    log "tree of the reference commit $REF: $(git -C "$REPO" rev-parse "$REF^{tree}")"
    tar -xf "$O/archive-$S.tar" -C "$SRC" 2> "$O/tar-errors-$S.txt"; log "tar extract exit code $?; error lines: $(wc -l < "$O/tar-errors-$S.txt")"
    V links "$(cygpath -m "$SRC")" "$REPO" "$SHA"
    log "blob check of the extracted files, before the build (git hash-object --no-filters against git ls-tree):"
    V extracted "$(cygpath -m "$SRC")" "$REPO" "$SHA" $HM scripts
    log "prepare end: $(date -Iseconds)"
    return 0
  fi
  bash <LOGS>/lk.sh check "$TAG" >/dev/null 2>&1 || { log "lock not held: $TAG"; return 9; }
  log "heavy lock held by this build: $TAG"
  log "blob check again, directly before the build:"
  V extracted "$(cygpath -m "$SRC")" "$REPO" "$SHA" $HM scripts
  rm -rf "$B"
  log "build start: $(date -Iseconds)"
  log "build command: PYTHON=<LOGS>/py3 bash scripts/harmonyos-build.sh $B --ohos-test (cwd = the extracted archive)"
  cd "$SRC" || return 1
  PYTHON=<LOGS>/py3 bash scripts/harmonyos-build.sh "$B" --ohos-test >> "$OUT" 2>&1; RC=$?
  log "build exit=$RC end: $(date -Iseconds)"
  bash <LOGS>/lk.sh release "$TAG" >> "$OUT" 2>&1
  log "blob check of the copy that hvigor compiled (the build script copies the module folders to the build folder), after the build:"
  V staged "$(cygpath -m "$B")" "$REPO" "$SHA" $HM
  log "hvigor BUILD SUCCESSFUL lines: $(cat "$B/build.log" "$B/build-ohostest.log" | grep -c 'BUILD SUCCESSFUL'); BUILD FAILED lines: $(cat "$B/build.log" "$B/build-ohostest.log" | grep -c 'BUILD FAILED')"
  log "raw hvigor logs: ArkTS:ERROR $(cat "$B/build.log" "$B/build-ohostest.log" | grep -c 'ArkTS:ERROR'); ArkTS:WARN app $(grep -c 'ArkTS:WARN' "$B/build.log") + ohosTest $(grep -c 'ArkTS:WARN' "$B/build-ohostest.log")"
  for f in emulator/entry-emulator-unsigned.hap ohosTest/entry-ohosTest-unsigned.hap default/entry-default-unsigned.hap; do
    f="$B/entry/build/default/outputs/$f"; if [ -f "$f" ]; then log "sha256 $(sha256sum "$f" | cut -d' ' -f1)  $(basename "$f")  ($(stat -c %s "$f") bytes)"; else log "missing $(basename "$f")"; fi
  done
  cp "$B/build.log" "$O/build-hvigor-all-$S.log"; cp "$B/build-ohostest.log" "$O/build-hvigor-ohosTest-$S.log"
  log "done: $(date -Iseconds)"
  return $RC
}
main "$(at)"; exit $?
