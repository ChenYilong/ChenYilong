#!/usr/bin/env bash
# waits until the Android batch (tag r39r5-b2) has had the lock and given it back, then runs block E; gives up at 03:35 so that nothing starts after that
END=$(date -d '2026-12-24 03:35' +%s); seen=0
while [ $(date +%s) -lt $END ]; do
  o=$(cat <LOGS>/heavy.lock/owner 2>/dev/null)
  case "$o" in "r39r5-b2 "*) seen=1;; *) [ $seen = 1 ] && break; grep -q 'gradle rc' <LOGS>/r5/logs/b2.status 2>/dev/null && break;; esac
  sleep 5
done
[ $(date +%s) -lt $END ] || { echo "GIVE UP: the Android batch was not through by 03:35, last owner '$o'"; exit 1; }
echo "Android batch through at $(date +%T)"; bash <LOGS>/r43/block-e.sh $(( (END-$(date +%s))/60 + 1 ))
