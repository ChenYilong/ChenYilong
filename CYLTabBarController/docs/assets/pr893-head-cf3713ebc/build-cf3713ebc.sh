#!/usr/bin/env bash
# usage: build.sh <lock tag>   builds both HAPs from the clean archive; the build .out and the hvigor logs start with the head line and end with the HAP sha256
TAG=$1; SHA=cf3713ebcc32d3e16928f55b30bbf92f9fed21bb; O=<LOGS>/r37; B=<OUT>/b-r37
bash <LOGS>/lk.sh check "$TAG" || exit 9
rm -rf "$B"
echo "head=$SHA" > $O/build-cf3713ebc.out
echo "build start: $(date -Iseconds)" >> $O/build-cf3713ebc.out
cd <SRC>/g37 || exit 1
PYTHON=<LOGS>/py3 bash scripts/harmonyos-build.sh <OUT>/b-r37 --ohos-test >> $O/build-cf3713ebc.out 2>&1
echo "build exit=$? end: $(date -Iseconds)" >> $O/build-cf3713ebc.out
