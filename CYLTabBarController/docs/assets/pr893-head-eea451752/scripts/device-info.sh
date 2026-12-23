#!/usr/bin/env bash
# usage: device-info.sh <lock tag> <block> <out dir>    first step of every block after the lock: host config.ini + running Emulator.exe + `param get` on the device
# -> <out dir>/device-<block>-eea451752.txt (also printed into the block log) and <LOGS>/r43/device-line-eea451752.txt (read by shots.py for the device line of every picture). Exit 11 = a value missing.
source <LOGS>/r43/common.sh; LOCKTAG=$1; BLOCK=$2; OD=$3
rm -f $W/device-line-$SHA.txt; lkchk
py -3 -I $W/devinfo.py $BLOCK $OD || { echo "STOP: device information incomplete (see device-$BLOCK-$SHA.txt)"; exit 11; }
