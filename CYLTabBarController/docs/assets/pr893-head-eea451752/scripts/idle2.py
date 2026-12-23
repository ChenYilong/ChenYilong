# usage: idle2.py <label> [prospective]   3 minutes of 5 s samples from cpu-sampler-eea451752.txt (the sampler is the CPU source; its totals match typeperf).
# default: the last 180 s of the file (retrospective); "prospective": wait 180 s and take the samples of those 180 s.
# requires mean <= 12 %, no sample > 60 %, at least 34 samples, no sampler GAP in the window; on failure logs the busiest processes (names only).
import sys, re, time, datetime, collections, os
LIM = float(os.environ.get('IDLE_MAX', '12'))   # limit of the mean in %; run-all.sh sets 20 for the blocks whose result does not depend on an idle host (A1, A2: the load follows; C: pictures)
F = '<LOGS>/r43/cpu-sampler-eea451752.txt'
label = sys.argv[1]; pro = len(sys.argv) > 2 and sys.argv[2] == 'prospective'
if pro: time.sleep(182)
now = datetime.datetime.now().astimezone()
rows = []; gap = False
for l in open(F, encoding='utf-8').read().splitlines():
    m = re.match(r'(\d{4}-\d\d-\d\dT[\d:.]+[+-]\d\d:\d\d) cpu=([\d.]+) top5=(\S*)', l)
    if m:
        t = datetime.datetime.fromisoformat(m[1])
        if (now - t).total_seconds() <= 182: rows.append((t, float(m[2]), m[3]))
    elif l.startswith('GAP') and rows: gap = True
v = [r[1] for r in rows]
mean = sum(v) / len(v) if v else 100; mx = max(v) if v else 100
ok = len(v) >= 34 and mean <= LIM and mx <= 60 and not gap
acc = collections.Counter()
for _, _, top in rows:
    for it in top.split(','):
        if ':' in it:
            n, p = it.rsplit(':', 1); acc[n] += float(p) / max(len(rows), 1)
line = f"{now.isoformat(timespec='seconds')} {label} ({'prospective' if pro else 'retrospective'}): {len(v)} samples, mean {mean:.1f} %, max {mx:.0f} %, limit of the mean {LIM:g} %, over 60 %: {sum(x > 60 for x in v)}, gap in window: {gap} -> {'WITHIN THE LIMIT' if ok else 'ABOVE THE LIMIT'}"
if not ok: line += '\n    busiest processes over the window (name, mean % of all CPUs): ' + ', '.join(f'{n} {p:.1f}' for n, p in acc.most_common(8))
print(line)
open('<LOGS>/r43/idle-checks-eea451752.txt', 'a', encoding='utf-8').write(line + '\n')
sys.exit(0 if ok else 1)
