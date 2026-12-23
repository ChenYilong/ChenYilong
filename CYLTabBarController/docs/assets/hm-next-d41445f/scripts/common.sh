# sourced by the r43 scripts. Everything here is for d41445f40396fd8e6639791dca891835818b01e6.
FULL=d41445f40396fd8e6639791dca891835818b01e6; SHA=d41445f40; TREE=58935a16f5667a2915eef82270082c097a88e0d5
W=<LOGS>/r68
BLD=<OUT>/b-r39-d41445f40/entry/build/default/outputs   # read only
HDC='<SDK>/default/openharmony/toolchains/hdc.exe'
AAWAIT=25     # seconds to wait after every cold start (aa start after a force-stop or an install)
DEV="-t 127.0.0.1:5555"
APPB=com.cyl.tabbar.harmony
export PYTHONUTF8=1      # MSYS_NO_PATHCONV=1 only per hdc call (hd), so host paths given to python are still converted
hd() { MSYS_NO_PATHCONV=1 "$HDC" $DEV "$(at)"; }
wp() { cygpath -w "$1"; }   # host path for hdc install: hdc needs backslashes (it takes <DRIVE>/x as a relative path)
lkchk() { bash <LOGS>/lk.sh check "$LOCKTAG" || { echo "LOCK LOST: stop"; exit 9; }; }   # before EVERY hdc command
flood() { hd shell "hilog -x | grep -c 'DispatchKeyEvent failed'" | tr -d '\r\n '; }
FDIR=/data/log/faultlog/faultlogger
# DRY RUN ONLY: R43_FAKE_HDC=<a script that prints canned text> replaces hdc, so nothing can reach the emulator; then there is no lock check and a short wait. Never set it for a real run.
if [ -n "$R43_FAKE_HDC" ]; then HDC=$R43_FAKE_HDC; AAWAIT=${R43_AA_WAIT:-1}; lkchk() { :; }; fi
# faultlog files of a whole block: names, sizes and times at its start and end; every NEW file of the app is copied, also when the block stops early (called by the EXIT traps).
fstart() { hd shell "ls -l $FDIR" 2>&1 | tr -d '\r' > "$OD/faultdir-$BLOCK-start-$SHA.txt"; echo "faultlog files at the start of block $BLOCK: $(grep -c '\.log' "$OD/faultdir-$BLOCK-start-$SHA.txt")"; }
fend() {
  [ -f "$OD/faultdir-$BLOCK-start-$SHA.txt" ] || { echo "no faultlog list at the start, none taken at the end"; return 0; }
  [ -n "$R43_FAKE_HDC" ] || bash <LOGS>/lk.sh check "$LOCKTAG" >/dev/null 2>&1 || { echo "lock not held at the end: no faultlog list"; return 0; }
  hd shell "ls -l $FDIR" 2>&1 | tr -d '\r' > "$OD/faultdir-$BLOCK-end-$SHA.txt"
  comm -13 <(awk '/\.log/{print $NF}' "$OD/faultdir-$BLOCK-start-$SHA.txt" | sort) <(awk '/\.log/{print $NF}' "$OD/faultdir-$BLOCK-end-$SHA.txt" | sort) > "$OD/faultdir-$BLOCK-new-$SHA.txt"
  echo "faultlog files at the end of block $BLOCK: $(grep -c '\.log' "$OD/faultdir-$BLOCK-end-$SHA.txt"), new: $(wc -l < "$OD/faultdir-$BLOCK-new-$SHA.txt")"
  if [ -s "$OD/faultdir-$BLOCK-new-$SHA.txt" ]; then mkdir -p "$OD/faultlogs-block-$BLOCK"; ( cd "$OD/faultlogs-block-$BLOCK" && while read -r f; do hd file recv "$FDIR/$f" "$f" < /dev/null 2>&1 | tr -d '\r'; done < "$OD/faultdir-$BLOCK-new-$SHA.txt" ); ls -l "$OD/faultlogs-block-$BLOCK"; fi
}
