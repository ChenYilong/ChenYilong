#!/usr/bin/env bash
# usage: coldrun.sh <lock tag> <RUN tag runI|runD> <scratch dir>
TAG=$1; export RUNTAG=$2; S=$3; export PYTHONUTF8=1; cd <LOGS>/r37; mkdir -p $S
H='<SDK>/default/openharmony/toolchains/hdc.exe'
bash <LOGS>/lk.sh check $TAG || exit 9
bash seg.sh start $RUNTAG-coldstarts
py -3 cold.py cf3713ebc $S tabs 10 > cold-tabs-$RUNTAG-cf3713ebc.out 2>&1
bash seg.sh end $RUNTAG-coldstarts
bash <LOGS>/lk.sh check $TAG || exit 9
bash seg.sh start $RUNTAG-fastloop
py -3 cold.py cf3713ebc $S fast 5 > cold-fast-$RUNTAG-cf3713ebc.out 2>&1
bash seg.sh end $RUNTAG-fastloop
cp $S/cold-tabs-$RUNTAG-cf3713ebc.json $S/cold-fast-$RUNTAG-cf3713ebc.json .
"$H" -t 127.0.0.1:5555 shell "hilog -x | grep -E 'onRecentKeyInput|onStartSceneFromRecent|ScheduleLaunchAbility'" > hilog-recents-matches-after-$RUNTAG-cf3713ebc.txt; echo "recents matches: $(wc -l < hilog-recents-matches-after-$RUNTAG-cf3713ebc.txt)  flood: $("$H" -t 127.0.0.1:5555 shell "hilog -x | grep -c 'DispatchKeyEvent failed'")" > coldrun-$RUNTAG-after.txt
echo done >> coldrun-$RUNTAG-after.txt
