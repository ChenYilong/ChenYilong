#!/usr/bin/env bash
# usage: block-a.sh <A1|A2> [N=5]       ONE lock hold: N ohosTest attempts under the controller-held load (55-70 % host mean), sampled in EVERY attempt.
#   A1 = whole ohosTest, the commit's own HAPs, current order            (labels a-cur-1..N)
#   A2 = variant (ii): -s class CYLTagListFirstMeasure, commit's HAPs, fresh process each   (labels a-cls-1..N)
# (variant (i), the scratch test HAP, is NOT built: the Mac decided. A1 and A2 are separate lock holds with separate files, separate controller logs and separate CPU groups.)
# Run it only after the owner said "yes". The sampler must already run (sampler-start.sh). Nothing is retried; a failed or hanging attempt stays in the files with its CPU samples.
source <LOGS>/r43/common.sh
BLOCK=$1; N=${2:-5}
case $BLOCK in A1) MODE=full; PFX=a-cur;; A2) MODE=class; PFX=a-cls;; *) echo "usage: block-a.sh A1|A2 [N]"; exit 2;; esac
LOCKTAG=r43-$BLOCK; OD=$W/out-$BLOCK-$SHA; mkdir -p $OD; exec > >(tee -a $OD/block-$BLOCK-$SHA.log) 2>&1
echo "== block $BLOCK $(date -Iseconds) sha $FULL tree $TREE"
# 0. host-only checks, before the lock
py -3 -I $W/chk-hap.py || { echo "STOP: HAP check failed"; exit 3; }
APPHAP=$BLD/emulator/entry-emulator-unsigned.hap; TESTHAP=$BLD/ohosTest/entry-ohosTest-unsigned.hap
[ -n "$(tail -n 1 $W/cpu-sampler-eea451752.txt 2>/dev/null)" ] || { echo "STOP: sampler writes nothing (start sampler-start.sh)"; exit 5; }
touch <LOGS>/priority-r43
bash $W/acq.sh $LOCKTAG 30 || { echo "STOP: lock busy"; exit 6; }
trap 'touch $W/controller.stop; sleep 12; powershell -NoProfile -File $W/load-kill43.ps1 -Label $BLOCK; fend; bash <LOGS>/lk.sh release $LOCKTAG' EXIT
# 1. device name (host + device), then the idle host before the load: the last 180 s retro, else 180 s prospective (stop when it fails twice)
fstart
bash $W/device-info.sh $LOCKTAG $BLOCK $OD || exit 11
py -3 $W/idle2.py $LOCKTAG-pre || py -3 $W/idle2.py $LOCKTAG-pre prospective || { echo "STOP: host not idle before the load"; exit 7; }
# 2. faultlog table before, install (uninstall first; complete output in install-$BLOCK-eea451752.txt; stops unless two success lines; 25 s wait after aa start)
lkchk; py -3 $W/faultlist.py $OD/faultlist-$BLOCK-before-$SHA.txt "$BLOCK before"
bash $W/seg.sh start $BLOCK-install; bash $W/install.sh $LOCKTAG $BLOCK $OD "$APPHAP" "$TESTHAP"; IRC=$?; bash $W/seg.sh end $BLOCK-install
[ $IRC -eq 0 ] || { echo "STOP: install.sh returned $IRC"; exit 8; }
# 3. the load: controller in the background, wait for READY (max 10 min)
rm -f $W/controller-READY-$BLOCK-$SHA.txt $W/controller.stop
bash $W/seg.sh start $BLOCK-load-ramp
nohup py -3 -I $W/controller43.py run --label $BLOCK --start-n 8 > $OD/controller-stdout-$BLOCK.txt 2>&1 &
CPID=$!
for i in $(seq 1 120); do [ -f $W/controller-READY-$BLOCK-$SHA.txt ] && break; lkchk; sleep 5; done
bash $W/seg.sh end $BLOCK-load-ramp
[ -f $W/controller-READY-$BLOCK-$SHA.txt ] || { echo "STOP: the load did not reach the 55-70 % band in 10 min (controller log kept)"; exit 10; }
cat $W/controller-READY-$BLOCK-$SHA.txt
# 4. the attempts (a failed one is kept; there is no retry)
bash $W/seg.sh start $BLOCK-all-attempts
for i in $(seq 1 $N); do
  echo "---- $PFX-$i $(date -Iseconds)"
  bash $W/attempt.sh $LOCKTAG $PFX-$i $MODE $OD || { echo "attempt $PFX-$i returned $? (lock lost?)"; break; }
done
bash $W/seg.sh end $BLOCK-all-attempts
# 5. stop the load (the EXIT trap also does it), faultlog table after, idle again for 3 minutes
touch $W/controller.stop; wait $CPID 2>/dev/null; powershell -NoProfile -File $W/load-kill43.ps1 -Label $BLOCK | tee $OD/load-kill-$BLOCK.txt
lkchk; py -3 $W/faultlist.py $OD/faultlist-$BLOCK-after-$SHA.txt "$BLOCK after"
lkchk; hd shell "bm uninstall -n $APPB" 2>&1 | tr -d "\r" | tee $OD/uninstall-after-$BLOCK-$SHA.txt
py -3 $W/idle2.py $LOCKTAG-post prospective || echo "NOTE: host not idle for 3 min after the load stopped (reported, not retried)"
py -3 $W/summ.py > /dev/null; cp $W/cpu-summary-$SHA.txt $W/cpu-samples-$PFX-*-$SHA.txt $OD/ 2>/dev/null
echo "== block $BLOCK done $(date -Iseconds)"
