#!/usr/bin/env bash
# usage: run.sh <lock tag> <build dir> <install|test> <out prefix>
TAG=$1; B=$2; MODE=$3; OUTP=$4
H='<SDK>/default/openharmony/toolchains/hdc.exe'; D="-t 127.0.0.1:5555"
bash <LOGS>/lk.sh check "$TAG" || exit 9
cd "$B" || exit 1
if [ "$MODE" = install ]; then
  "$H" $D shell bm uninstall -n com.cyl.tabbar.harmony
  APP=$(find entry/build -path "*outputs/emulator*" -name "entry-*.hap" | head -1); TEST=$(find entry/build -name "entry-ohosTest*.hap" | head -1)
  bash <LOGS>/lk.sh check "$TAG" || exit 9
  "$H" $D install -r "$APP"; "$H" $D install -r "$TEST"
  "$H" $D shell aa start -b com.cyl.tabbar.harmony -a EntryAbility; sleep 8
  exit 0
fi
bash <LOGS>/lk.sh check "$TAG" || exit 9
echo "flood before: $("$H" $D shell "hilog -x | grep -c 'DispatchKeyEvent failed'")  device clock: $("$H" $D shell date '+%F_%T')  start: $(date -Iseconds)" > $OUTP.meta
"$H" $D shell aa test -b com.cyl.tabbar.harmony -m entry_test -s unittest OpenHarmonyTestRunner -s timeout 15000 > $OUTP.log 2>&1
echo "end: $(date -Iseconds)  flood after: $("$H" $D shell "hilog -x | grep -c 'DispatchKeyEvent failed'")  recents lines: $("$H" $D shell "hilog -x | grep -c -E 'onRecentKeyInput|onStartSceneFromRecent|ScheduleLaunchAbility'")" >> $OUTP.meta
grep -E "Tests run" $OUTP.log | sed 's/.*Tests run/Tests run/' >> $OUTP.meta
cat $OUTP.meta
