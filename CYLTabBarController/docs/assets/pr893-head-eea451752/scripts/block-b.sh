#!/usr/bin/env bash
# usage: block-b.sh      ONE lock hold: ONE attempt without added load of the whole ohosTest (commit's HAPs, current order), label b-quiet-1. No load.
source <LOGS>/r43/common.sh; BLOCK=B; LOCKTAG=r43-B; OD=$W/out-B-$SHA; mkdir -p $OD; exec > >(tee -a $OD/block-B-$SHA.log) 2>&1
echo "== block B $(date -Iseconds) sha $FULL tree $TREE"
py -3 -I $W/chk-hap.py || { echo "STOP: HAP check failed"; exit 3; }
APPHAP=$BLD/emulator/entry-emulator-unsigned.hap; TESTHAP=$BLD/ohosTest/entry-ohosTest-unsigned.hap
[ -n "$(tail -n 1 $W/cpu-sampler-eea451752.txt 2>/dev/null)" ] || { echo "STOP: sampler writes nothing"; exit 5; }
touch <LOGS>/priority-r43
bash $W/acq.sh $LOCKTAG 30 || { echo "STOP: lock busy"; exit 6; }
trap 'fend; bash <LOGS>/lk.sh release $LOCKTAG' EXIT
fstart
bash $W/device-info.sh $LOCKTAG $BLOCK $OD || exit 11
py -3 $W/idle2.py $LOCKTAG-pre || py -3 $W/idle2.py $LOCKTAG-pre prospective || { echo "STOP: host busier than the limit"; exit 7; }
lkchk; py -3 $W/faultlist.py $OD/faultlist-B-before-$SHA.txt "B before"
bash $W/seg.sh start B-install; bash $W/install.sh $LOCKTAG $BLOCK $OD "$APPHAP" "$TESTHAP"; IRC=$?; bash $W/seg.sh end B-install
[ $IRC -eq 0 ] || { echo "STOP: install.sh returned $IRC"; exit 8; }
bash $W/attempt.sh $LOCKTAG b-quiet-1 full $OD
lkchk; py -3 $W/faultlist.py $OD/faultlist-B-after-$SHA.txt "B after"
lkchk; hd shell "bm uninstall -n $APPB" 2>&1 | tr -d '\r' | tee $OD/uninstall-after-B-$SHA.txt
py -3 $W/summ.py > /dev/null; cp $W/cpu-summary-$SHA.txt $W/cpu-samples-b-quiet-*-$SHA.txt $OD/ 2>/dev/null
echo "== block B done $(date -Iseconds)"
