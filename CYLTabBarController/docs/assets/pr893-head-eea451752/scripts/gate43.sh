#!/usr/bin/env bash
# usage: gate43.sh <not before HH:MM as epoch> <give up epoch>   host only, takes NO lock: waits until the last 180 s of the sampler pass the idle rule of idle2.py.
# Before the give-up time it exits 0 when idle; at the give-up time exit 1 with the busiest processes. Writes one line per minute into gate-eea451752.txt.
NB=$1; END=$2; F=<LOGS>/r43/gate-eea451752.txt; n=0
while :; do
  now=$(date +%s)
  R=$(py -3 -X utf8 <LOGS>/r43/idlepeek.py); RC=$?
  [ $((n % 6)) = 0 ] && echo "$R | lock: $(cat <LOGS>/heavy.lock/owner 2>/dev/null || echo free)" >> $F
  n=$((n+1))
  if [ $RC -eq 0 ] && [ $now -ge $NB ]; then echo "GATE IDLE $R"; exit 0; fi
  [ $now -ge $END ] && { echo "GATE GIVE UP $R"; exit 1; }
  sleep 10
done
