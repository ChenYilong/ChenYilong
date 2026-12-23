#!/usr/bin/env bash
# usage: block-e.sh [max minutes to wait for the lock]     ONE lock hold: one trial start, then 30 cold starts (City 10, Message 10, Me 10), each watched for 25 s after the tap. No load added.
source <LOGS>/r43/common.sh; BLOCK=E; LOCKTAG=r43-E; OD=$W/out-E-$SHA; mkdir -p $OD/scratch; exec > >(tee -a $OD/block-E-$SHA.log) 2>&1
echo "== block E $(date -Iseconds) sha $FULL tree $TREE"
py -3 -I $W/chk-hap.py || { echo "STOP: HAP check failed"; exit 3; }
APPHAP=$BLD/emulator/entry-emulator-unsigned.hap; TESTHAP=$BLD/ohosTest/entry-ohosTest-unsigned.hap
bash $W/acq.sh $LOCKTAG ${1:-20} || { echo "STOP: lock busy"; exit 6; }
trap 'fend; bash $W/sampler-E-stop.sh; bash <LOGS>/lk.sh release $LOCKTAG' EXIT
H=$(git ls-remote https://github.com/<ACCOUNT>/CYLTabBarController.git refs/heads/chore/remaining-tasks-2026-12-20 | cut -c1-40); echo "head of the pull request: $H"
fstart; bash $W/sampler-E-start.sh
f1=$(flood); sleep 5; echo "key flood $f1, 5 s later $(flood)"
bash $W/device-info.sh $LOCKTAG $BLOCK $OD || exit 11
bash $W/install.sh $LOCKTAG $BLOCK $OD "$APPHAP" "$TESTHAP" || { echo "STOP: install"; exit 8; }
lkchk; echo "-- one trial start, not part of the series"; py -3 $W/cold25.py $FULL $OD/scratch 1 trial || { echo "STOP: the script failed in the trial start"; exit 15; }
grep -q '"verdict"' $OD/scratch/cold25-trial.json || { echo "STOP: no trial result"; exit 15; }
lkchk; echo "-- the series"; py -3 $W/cold25.py $FULL $OD/scratch 10
cp $OD/scratch/cold25*.json $OD/; echo "key flood at the end $(flood)"
lkchk; py -3 $W/faultlist.py $OD/faultlist-E-after-$SHA.txt "E after"
lkchk; hd shell "aa force-stop $APPB" | tr -d '\r'
lkchk; hd shell "bm uninstall -n $APPB" 2>&1 | tr -d '\r' | tee $OD/uninstall-after-E-$SHA.txt
echo "== block E done $(date -Iseconds)"
