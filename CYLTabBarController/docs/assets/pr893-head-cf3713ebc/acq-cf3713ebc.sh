#!/usr/bin/env bash
# usage: acq.sh <tag> <max minutes>   tight lock loop (1 s), same lock directory and owner format as lk.sh; writes nothing while waiting
L=<LOGS>/heavy.lock; end=$(( $(date +%s) + $2*60 ))
while :; do
  if mkdir "$L" 2>/dev/null; then echo "$1 $(date -Iseconds)" > "$L/owner"; echo "GOT $1 $(date -Iseconds)"; exit 0; fi
  [ "$(date +%s)" -ge "$end" ] && { echo "BUSY $(cat $L/owner 2>/dev/null)"; exit 1; }
  sleep 1
done
