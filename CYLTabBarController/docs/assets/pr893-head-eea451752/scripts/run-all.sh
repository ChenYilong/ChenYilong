#!/usr/bin/env bash
# usage: run-all.sh [first block]   A1, A2, B, C one after the other. Before each block: PR head unchanged, host idle for 3 min (waits up to 15 min). Stops at the first block that returns non-zero. No attempt is repeated.
cd <LOGS>/r43; FIRST=${1:-A1}; GO=0; LOG=run-all-eea451752.log
say() { echo "$(date +%T) $*" | tee -a $LOG; }
source <LOGS>/r43/common.sh
# key flood check once, with the lock held for these few seconds
LOCKTAG=r43-pre; bash acq.sh $LOCKTAG 5 || { say "STOP lock busy at the preflight"; exit 6; }
f1=$(flood); sleep 5; f2=$(flood); st=$(hd shell "param get const.product.software.version" 2>&1 | tr -d '\r' | head -1); bash <LOGS>/lk.sh release $LOCKTAG >/dev/null
say "preflight: key flood count $f1 then $f2, device $st"
[[ $f1 =~ ^[0-9]+$ && $f2 =~ ^[0-9]+$ ]] || { say "STOP device does not answer"; exit 12; }
[ $((f2-f1)) -gt 20 ] && { say "STOP key flood"; exit 13; }
for B in A1 A2 B C; do
  [ $B = $FIRST ] && GO=1; [ $GO = 1 ] || continue
  touch <LOGS>/quiet-r43
  H=$(git ls-remote https://github.com/<ACCOUNT>/CYLTabBarController.git refs/heads/chore/remaining-tasks-2026-12-20 | cut -c1-40)
  [ "$H" = "$FULL" ] || { say "STOP PR 893 head is '$H'"; exit 14; }
  case $B in B) export IDLE_MAX=16;; *) export IDLE_MAX=20;; esac
  say "waiting for idle before $B (mean of 3 min at most $IDLE_MAX %)"
  bash gate43.sh 0 $(( $(date +%s) + ${GATE_MIN:-15}*60 )) | tee -a $LOG; [ ${PIPESTATUS[0]} -eq 0 ] || { say "NOT IDLE before $B: this block did not start"; [ $B = B ] && continue; exit 7; }
  say "start $B"
  case $B in A1|A2) bash run-a.sh $B;; B) bash block-b.sh;; C) bash block-c.sh;; esac; RC=$?
  say "end $B rc $RC"; [ $RC -eq 0 ] || exit $RC
done
rm -f <LOGS>/quiet-r43; say "all blocks done"
