#!/usr/bin/env bash
# usage: run-a.sh A1|A2   runs block-a.sh and switches the quiet flag: quiet until the load is ready, free during the attempts, quiet again after the last attempt.
B=$1; cd <LOGS>/r43; SHA=eea451752; M=<LOGS>/r43/.start-$B; touch $M <LOGS>/quiet-r43; S=$(date +%s)
bash block-a.sh $B 5 & P=$!
( while kill -0 $P 2>/dev/null; do
    if [ -e <LOGS>/quiet-r43 ] && [ controller-READY-$B-$SHA.txt -nt $M ] && [ ! -e controller.stop ]; then rm -f <LOGS>/quiet-r43; echo "quiet off $(date +%T)"; fi
    if [ ! -e <LOGS>/quiet-r43 ] && [ -e controller.stop ]; then touch <LOGS>/quiet-r43; echo "quiet on $(date +%T)"; fi
    sleep 3; done ) &
wait $P; RC=$?; touch <LOGS>/quiet-r43; echo "run-a $B rc $RC after $(( $(date +%s)-S )) s"; exit $RC
