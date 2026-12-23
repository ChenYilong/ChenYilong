#!/usr/bin/env bash
# usage: frames.sh <lock tag>   all frames of item 36, one script after the other; each step logs to frames-<step>-cf3713ebc.log
export PYTHONUTF8=1; cd <LOGS>/r37; SHA=cf3713ebcc32d3e16928f55b30bbf92f9fed21bb; T=$1; S=<LOGS>/r37/scratch-frames; F=<LOGS>/r37/frames; mkdir -p $S $F
step(){ n=$1; shift; bash <LOGS>/lk.sh check $T || exit 9; bash seg.sh start frames-$n; "$(at)" > frames-$n-cf3713ebc.log 2>&1; echo "step $n exit $?" >> frames-steps-cf3713ebc.log; bash seg.sh end frames-$n; }
step shots-abcdefghi py -3 shots.py $SHA $S/shots a,b,c,d,e,f,g,h,i $F
step countdown-running env CD1=1 TAGN=cd1 py -3 frames35.py $SHA $S/cd1 $F
step w3 env SKIPW4=1 py -3 hand.py $SHA $S/w3 $F
step backids py -3 backids.py $SHA $S/back $F
step rive-pag py -3 frame5.py $SHA $S/rive $F
step tabloop py -3 tabframes.py $SHA $S/tab $F
