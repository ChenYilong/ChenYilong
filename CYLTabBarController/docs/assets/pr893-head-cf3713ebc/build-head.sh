#!/usr/bin/env bash
# usage: build-head.sh <lock tag> <full commit sha> [reference sha for the second tree hash]
# Builds both HAPs of one commit from a clean `git archive` in a new empty directory. Compile only: no emulator, no hdc, no ohosTest run.
# Every identity line of the log is read from the archive or from git itself, none is typed by hand:
#   - the commit id stored in the tar header (git get-tar-commit-id),
#   - the tree hash of the extracted files (git write-tree over the files that were extracted, before the build touches them),
#   - git rev-parse of the commit and of its tree (and of the reference commit's tree) in the repository.
TAG=$1; SHA=$2; REF=${3:-cf3713ebcc32d3e16928f55b30bbf92f9fed21bb}
S=${SHA:0:9}; O=<LOGS>/r39; SRC=<SRC>/g39-$S; B=<OUT>/b-r39-$S
REPO="<HOME>/<CLOUD>/Documents/GitHub/CYLTabBarController"
OUT=$O/build-$S.out
rm -rf "$SRC" "$B" "$O/tree-tar-$S.git"; mkdir -p "$SRC"
: > "$OUT"
log() { echo "$(at)" >> "$OUT"; }
log "build start: $(date -Iseconds)"
log "archive command: git -c core.autocrlf=false -c core.eol=lf archive --format=tar <sha> (the repository on this host has core.autocrlf=true, which would turn the archive into CRLF files)"
log "host: $(uname -s) git $(git --version)"
log "archived commit (git rev-parse of the commit that is archived): $(git -C "$REPO" rev-parse "$SHA^{commit}")"
git -C "$REPO" -c core.autocrlf=false -c core.eol=lf archive --format=tar "$SHA" > "$O/archive-$S.tar" || { log "archive failed"; exit 1; }
log "archive file: $(sha256sum "$O/archive-$S.tar" | cut -d' ' -f1)  $(stat -c %s "$O/archive-$S.tar") bytes"
log "commit id stored in the tar header (git get-tar-commit-id < archive.tar): $(git get-tar-commit-id < "$O/archive-$S.tar")"
tar -xf "$O/archive-$S.tar" -C "$SRC" 2> "$O/tar-errors-$S.txt"; TARRC=$?
log "tar extract exit code $TARRC; error lines: $(wc -l < "$O/tar-errors-$S.txt") (symlinks cannot be created on this Windows host without Developer Mode)"
log "extracted into an empty directory: $(find "$SRC" -type f | wc -l) files"
log "tree check of the archive (py -3 tree-from-tar.py: reads the tar file itself, no working copy):"
py -3 -X utf8 "$O/tree-from-tar.py" "$O/archive-$S.tar" "$O/tree-tar-$S.git" "$REPO" "$SHA" >> "$OUT" 2>&1
log "tree of the reference commit (git rev-parse $REF^{tree}): $(git -C "$REPO" rev-parse "$REF^{tree}")"
log "head=$(git get-tar-commit-id < "$O/archive-$S.tar")"
log "build command: PYTHON=<LOGS>/py3 bash scripts/harmonyos-build.sh $B --ohos-test (cwd = the extracted archive)"
[ -n "$DRY" ] && { log "dry run: no build"; exit 0; }
if bash /c/w/lk.sh check "$TAG" >/dev/null 2>&1; then HAVELOCK=1; log "heavy lock held by this build: $TAG"
elif [ -n "$NOLOCK" ]; then HAVELOCK=0; log "NO heavy lock for this build (it is held by another project's worker since 17:26; compile only: no emulator, no hdc, no test run)"
else log "lock not held: $TAG"; exit 9; fi
cd "$SRC" || exit 1
PYTHON=<LOGS>/py3 bash scripts/harmonyos-build.sh "$B" --ohos-test >> "$OUT" 2>&1
RC=$?
log "build exit=$RC end: $(date -Iseconds)"
log "hvigor BUILD SUCCESSFUL lines: $(grep -c 'BUILD SUCCESSFUL' "$OUT")"
log "ArkTS error count: $(grep -c 'ArkTS:ERROR' "$OUT")  ArkTS warning count: $(grep -c 'ArkTS:WARN' "$OUT")  hvigor ERROR lines: $(grep -c -E 'hvigor .*ERROR' "$OUT")  hvigor WARN lines: $(grep -c -E 'hvigor .*WARN' "$OUT")"
for f in "$B/entry/build/default/outputs/emulator/entry-emulator-unsigned.hap" "$B/entry/build/default/outputs/ohosTest/entry-ohosTest-unsigned.hap" "$B/entry/build/default/outputs/default/entry-default-unsigned.hap"; do
  if [ -f "$f" ]; then log "sha256 $(sha256sum "$f" | cut -d' ' -f1)  $(basename "$f")  ($(stat -c %s "$f") bytes)"; else log "missing $(basename "$f")"; fi
done
[ "$HAVELOCK" = 1 ] && bash /c/w/lk.sh release "$TAG" >> "$OUT" 2>&1
exit $RC
