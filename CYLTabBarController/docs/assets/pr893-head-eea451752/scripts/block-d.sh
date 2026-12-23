#!/usr/bin/env bash
# usage: block-d.sh      ONE lock hold: the cancelled drag (W4) once more, with a longer finger movement. No other step.
source <LOGS>/r43/common.sh; BLOCK=D; LOCKTAG=r43-D; OD=$W/out-D-$SHA; mkdir -p $OD/scratch $OD/frames; exec > >(tee -a $OD/block-D-$SHA.log) 2>&1
echo "== block D $(date -Iseconds) sha $FULL tree $TREE"
py -3 -I $W/chk-hap.py || { echo "STOP: HAP check failed"; exit 3; }
APPHAP=$BLD/emulator/entry-emulator-unsigned.hap; TESTHAP=$BLD/ohosTest/entry-ohosTest-unsigned.hap
bash $W/acq.sh $LOCKTAG 10 || { echo "STOP: lock busy"; exit 6; }
trap 'fend; bash <LOGS>/lk.sh release $LOCKTAG' EXIT
fstart
bash $W/device-info.sh $LOCKTAG $BLOCK $OD || exit 11
bash $W/install.sh $LOCKTAG $BLOCK $OD "$APPHAP" "$TESTHAP" || { echo "STOP: install"; exit 8; }
lkchk; py -3 $W/frames43h2.py $FULL $OD/scratch $OD/frames 2>&1 | tee $OD/frames43h2-stdout.txt
cp $OD/scratch/evidence43h2.txt $OD/ 2>/dev/null
lkchk; hd shell "aa force-stop $APPB" | tr -d '\r'
lkchk; hd shell "bm uninstall -n $APPB" 2>&1 | tr -d '\r' | tee $OD/uninstall-after-D-$SHA.txt
echo "== block D done $(date -Iseconds)"
