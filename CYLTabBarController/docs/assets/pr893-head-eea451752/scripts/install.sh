#!/usr/bin/env bash
# usage: install.sh <lock tag> <block> <out dir> <app hap> <test hap>      (lock held by the caller; used by EVERY block that installs: A1, A2, B, C)
# Writes the COMPLETE output (no tail) of uninstall, both installs and aa start into <out dir>/install-<block>-eea451752.txt, also into the block log.
# Stops (exit 8) unless the install sections hold exactly two "install bundle successfully" lines, one per HAP path. Tries to read the installed files' sha256 on the device
# and compares them with the host sha256 taken right before each install (a refusal of the device shell is written into the file and the HAPs are then NOT called verified; that does not stop the block).
source <LOGS>/r43/common.sh; LOCKTAG=$1; BLOCK=$2; OD=$3; APPHAP=$4; TESTHAP=$5
F=$OD/install-$BLOCK-$SHA.txt; HS=$OD/hostsha-$BLOCK-$SHA.txt; RAW=$OD/devsha-raw-$BLOCK-$SHA.txt; : > $F; : > $HS; : > $RAW
say() { echo "$(at)" | tee -a $F; }
hdp() { hd "$(at)" 2>&1 | tr -d '\r' | tee -a $F; }
say "== block $BLOCK install, host time $(date -Iseconds)"
lkchk; say "== bm uninstall"; hdp shell "bm uninstall -n $APPB"
for K in app test; do
  H=$APPHAP; [ $K = test ] && H=$TESTHAP
  say "== host sha256 before install $K"; L="$(sha256sum "$H" | cut -d' ' -f1) $(basename "$H") $(stat -c %s "$H") bytes"; say "$L"; echo "$L" >> $HS
  lkchk; say "== install $K $(wp "$H")"; hdp install -r "$(wp "$H")"
done
py -3 -I $W/instcheck.py install $F "$APPHAP" "$TESTHAP" | tee -a $F; [ ${PIPESTATUS[0]} -eq 0 ] || { say "STOP: install check failed (see the sections above)"; exit 8; }
lkchk; say "== aa start (cold start, then a wait of $AAWAIT s)"; hdp shell "aa start -b $APPB -a EntryAbility"; sleep $AAWAIT
lkchk; say "== bm dump -n $APPB"; hd shell "bm dump -n $APPB" 2>&1 | tr -d '\r' > $RAW.dump; tee -a $F < $RAW.dump > /dev/null; echo "(bm dump: $(wc -l < $RAW.dump) lines, complete text above)" >> $F
say "== installed files on the device (ls, sha256sum, find)"
py -3 -I $W/instcheck.py paths $RAW.dump > $RAW.paths
if [ ! -s $RAW.paths ]; then say "no path found in bm dump"; fi
while read -r P; do
  [ -z "$P" ] && continue
  { echo "--- $P"; hd shell "ls -ld '$P' 2>&1; sha256sum '$P' 2>&1; find '$P' -name '*.hap' 2>&1" | tr -d '\r'; } >> $RAW
  for HP in $(hd shell "find '$P' -name '*.hap' 2>/dev/null" | tr -d '\r'); do lkchk; { echo "--- $HP"; hd shell "ls -l '$HP' 2>&1; sha256sum '$HP' 2>&1" | tr -d '\r'; } >> $RAW; done
done < $RAW.paths
cat $RAW >> $F
say "== verdict (device sha256 against the host sha256 taken before each install)"
py -3 -I $W/instcheck.py devsha $HS $RAW | tee -a $F
say "== end of install output, host time $(date -Iseconds)"
exit 0
