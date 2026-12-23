#!/usr/bin/env bash
# usage: attempt.sh <lock tag> <label> <full|class> <out dir>      ONE ohosTest attempt (the lock must be held by the caller; the HAPs are installed).
# full  = the whole ohosTest in the commit's order (or in variant (i)'s order when the scratch test HAP is installed)
# class = variant (ii): only the suite CYLTagListFirstMeasure, in a fresh process (aa force-stop first), commit's own HAPs
# No retry: whatever the attempt does (pass, fail, freeze, timeout) is kept and reported. Exit code 0 even for a failed attempt; 9 = lock lost.
source <LOGS>/r43/common.sh; LOCKTAG=$1; LBL=$2; MODE=$3; OD=$4
mkdir -p "$OD"; cd "$OD" || exit 1
P="$LBL-$SHA"
lkchk
echo "commit $FULL tree $TREE" > $P.meta; echo "attempt $LBL mode=$MODE host start $(date -Iseconds)" >> $P.meta
# 1. flood check, twice 5 s apart (counts of 'DispatchKeyEvent failed' in the hilog ring buffer)
F1=$(flood); sleep 5; lkchk; F2=$(flood)
echo "flood before: $F1 then (5 s later) $F2" >> $P.meta
# 2. faultlog list before (names only; the full table is made per block by faultlist.py)
hd shell "ls $FDIR" | tr -d '\r' | sort > $P.faultdir-before.txt
# 3. fresh process: stop the app (the test ability runs inside the app's process), settle 4 s
lkchk; hd shell "aa force-stop $APPB" > /dev/null; sleep 4
echo "device clock before: $(hd shell "date '+%F %T'" | tr -d '\r')" >> $P.meta
# 4. the attempt itself, inside a CPU sampler segment (the sampler runs on the host the whole time)
EXTRA=""; [ "$MODE" = class ] && EXTRA="-s class CYLTagListFirstMeasure"
lkchk; SEGOPEN=1; trap '[ "$SEGOPEN" = 1 ] && bash <LOGS>/r43/seg.sh end "$LBL"' EXIT; bash <LOGS>/r43/seg.sh start "$LBL"; T0=$(date +%s)
echo "# commit $FULL tree $TREE attempt $LBL (this line is written by the host script)" > $P.log
MSYS_NO_PATHCONV=1 timeout 480 "$HDC" $DEV shell aa test -b $APPB -m entry_test -s unittest OpenHarmonyTestRunner $EXTRA -s timeout 15000 >> $P.log 2>&1; RC=$?
T1=$(date +%s); bash <LOGS>/r43/seg.sh end "$LBL"; SEGOPEN=0
echo "aa test exit code: $RC (124 = the host timeout of 480 s ended it)  seconds: $((T1-T0))  host end $(date -Iseconds)" >> $P.meta
echo "device clock after: $(hd shell "date '+%F %T'" | tr -d '\r')" >> $P.meta
# 5. after: flood, recents (strict = only a recents key; wide = also normal launches), freeze lines, faultlog list and NEW files
lkchk
echo "flood after: $(flood)" >> $P.meta
hd shell "hilog -x | grep -E 'onRecentKeyInput|onStartSceneFromRecent|ScheduleLaunchAbility'" | tr -d '\r' > $P.recents-wide.txt
grep -E 'onRecentKeyInput|onStartSceneFromRecent' $P.recents-wide.txt > $P.recents-strict.txt
echo "recents strict lines: $(wc -l < $P.recents-strict.txt)   wide lines (also normal launches): $(wc -l < $P.recents-wide.txt)" >> $P.meta
echo "hilog lines THREAD_BLOCK/APP_FREEZE: $(hd shell "hilog -x | grep -c -E 'THREAD_BLOCK|APP_FREEZE'" | tr -d '\r\n ')" >> $P.meta
hd shell "ls $FDIR" | tr -d '\r' | sort > $P.faultdir-after.txt
comm -13 $P.faultdir-before.txt $P.faultdir-after.txt > $P.faultdir-new.txt
echo "new faultlog files: $(wc -l < $P.faultdir-new.txt) ($(tr '\n' ' ' < $P.faultdir-new.txt))" >> $P.meta
if [ -s $P.faultdir-new.txt ]; then mkdir -p faultlogs-$P; while read -r f; do [ -n "$f" ] && hd file recv "$FDIR/$f" "faultlogs-$P/$f" >> $P.recv.txt 2>&1; done < $P.faultdir-new.txt; fi
# 6. the cases and the summary line
py -3 <LOGS>/r43/cases.py $P.log $P.cases.txt >> $P.meta 2>&1
grep -E "Tests run|OHOS_REPORT_CODE|OHOS_REPORT_RESULT" $P.log | tail -4 >> $P.meta
echo "host done $(date -Iseconds)" >> $P.meta
cat $P.meta
exit 0
