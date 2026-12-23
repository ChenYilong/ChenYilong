#!/usr/bin/env bash
# usage: block-c.sh      ONE lock hold: the frames of block C in one session (batch 2, 3, 5) and the back-id log with the asserted id of the page that opens. Idle host.
# Both HAPs are installed (install.sh is the same in every block and wants two success lines); the frames use only the entry HAP.
source <LOGS>/r43/common.sh; BLOCK=C; LOCKTAG=r43-C; OD=$W/out-C-$SHA; mkdir -p $OD $OD/scratch $OD/frames; exec > >(tee -a $OD/block-C-$SHA.log) 2>&1
echo "== block C $(date -Iseconds) sha $FULL tree $TREE"
py -3 -I $W/chk-hap.py || { echo "STOP: HAP check failed"; exit 3; }
APPHAP=$BLD/emulator/entry-emulator-unsigned.hap; TESTHAP=$BLD/ohosTest/entry-ohosTest-unsigned.hap
[ -n "$(tail -n 1 $W/cpu-sampler-eea451752.txt 2>/dev/null)" ] || { echo "STOP: sampler writes nothing"; exit 5; }
touch <LOGS>/priority-r43
bash $W/acq.sh $LOCKTAG 30 || { echo "STOP: lock busy"; exit 6; }
trap 'fend; bash <LOGS>/lk.sh release $LOCKTAG' EXIT
fstart
bash $W/device-info.sh $LOCKTAG $BLOCK $OD || exit 11      # writes device-line-eea451752.txt, which shots.py needs for every picture
py -3 $W/idle2.py $LOCKTAG-pre || py -3 $W/idle2.py $LOCKTAG-pre prospective || { echo "STOP: host not idle"; exit 7; }
lkchk; py -3 $W/faultlist.py $OD/faultlist-C-before-$SHA.txt "C before"
lkchk; echo "flood: $(flood), 5 s later:"; sleep 5; lkchk; flood; echo
bash $W/seg.sh start C-install; bash $W/install.sh $LOCKTAG $BLOCK $OD "$APPHAP" "$TESTHAP"; IRC=$?; bash $W/seg.sh end C-install
[ $IRC -eq 0 ] || { echo "STOP: install.sh returned $IRC"; exit 8; }
lkchk; bash $W/seg.sh start C-frames
py -3 $W/frames43c.py $FULL $OD/scratch $OD/frames 2>&1 | tee $OD/frames43c-stdout.txt
lkchk; py -3 $W/backids43.py $FULL $OD/scratch $OD/frames 2>&1 | tee $OD/backids43-stdout.txt
lkchk; py -3 $W/frames43h.py $FULL $OD/scratch $OD/frames 2>&1 | tee $OD/frames43h-stdout.txt
bash $W/seg.sh end C-frames
cp $OD/scratch/evidence43h.txt $OD/scratch/evidence43c.txt $OD/scratch/backids43.txt $OD/ 2>/dev/null
grep -c "BACKID .* FAIL" $OD/backids43.txt | sed 's/^/back-id assertions FAIL: /'; grep "BACKID" $OD/backids43.txt
lkchk; hd shell "aa force-stop $APPB" | tr -d '\r'
lkchk; py -3 $W/faultlist.py $OD/faultlist-C-after-$SHA.txt "C after"
lkchk; hd shell "bm uninstall -n $APPB" 2>&1 | tr -d '\r' | tee $OD/uninstall-after-C-$SHA.txt
py -3 $W/summ.py > /dev/null; cp $W/cpu-summary-$SHA.txt $OD/ 2>/dev/null
echo "== block C done $(date -Iseconds)"
