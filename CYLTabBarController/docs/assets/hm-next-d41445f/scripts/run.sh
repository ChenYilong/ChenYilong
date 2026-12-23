#!/usr/bin/env bash
# ONE lock hold: build of d41445f40 (compile, no emulator), then one whole ohosTest, failed cases again alone, the language check. usage: run.sh [max minutes to wait]
source <LOGS>/r68/common.sh; LOCKTAG=r68-hm; BLOCK=N; OD=$W/out-$SHA; mkdir -p $OD; exec > >(tee -a $OD/run-$SHA.log) 2>&1
echo "== $(date -Iseconds) sha $FULL tree $TREE; waiting for the lock"
bash $W/acq.sh $LOCKTAG ${1:-150} || { echo "STOP: lock busy"; exit 6; }
trap 'fend; bash $W/sampler-stop.sh; bash <LOGS>/lk.sh release $LOCKTAG' EXIT
if ! py -3 -I $W/chk-hap.py >/dev/null 2>&1; then bash $W/build.sh build $LOCKTAG $FULL; echo "build rc=$? $(date -Iseconds)"; tail -8 <LOGS>/r39/build-$SHA.out; fi
py -3 -I $W/chk-hap.py || { echo "STOP: HAP check failed"; exit 3; }
APPHAP=$BLD/emulator/entry-emulator-unsigned.hap; TESTHAP=$BLD/ohosTest/entry-ohosTest-unsigned.hap
lkchk; hd shell "echo up" | grep -q up || { echo "STOP: the emulator does not answer: $("$HDC" list targets | tr -d '\r')"; exit 12; }
fstart; bash $W/sampler-start.sh
bash $W/device-info.sh $LOCKTAG $BLOCK $OD || exit 11
bash $W/install.sh $LOCKTAG $BLOCK $OD "$APPHAP" "$TESTHAP" | tail -5; [ ${PIPESTATUS[0]} -eq 0 ] || { echo "STOP: install"; exit 8; }
bash $W/attempt.sh $LOCKTAG whole-1 full $OD
lkchk; py -3 -X utf8 $W/one.py $OD $OD/whole-1-$SHA.cases.txt $LOCKTAG
lkchk; py -3 -X utf8 $W/lang.py $OD
lkchk; py -3 $W/faultlist.py $OD/faultlist-after-$SHA.txt "after the run"
lkchk; hd shell "aa force-stop $APPB; bm uninstall -n $APPB" | tr -d '\r'
echo "== done $(date -Iseconds)"
