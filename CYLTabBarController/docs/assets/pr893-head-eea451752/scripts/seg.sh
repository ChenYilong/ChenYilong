#!/usr/bin/env bash
# usage: seg.sh start|end <segment name>   appends "<ISO host time> <START|END> <name>" to segments-eea451752.txt
echo "$(date +%Y-%m-%dT%H:%M:%S.000%:z) $(echo $1 | tr a-z A-Z) $2" >> <LOGS>/r43/segments-eea451752.txt
