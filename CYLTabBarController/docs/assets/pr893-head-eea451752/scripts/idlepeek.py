# same rule as idle2.py (last 182 s, mean <= 12, max <= 60, >= 34 samples, no GAP); writes nothing. Exit 0 idle, 1 not idle.
import re, datetime, collections, sys, os
F = '<LOGS>/r43/cpu-sampler-eea451752.txt'
with open(F, 'rb') as f:
    f.seek(max(0, os.path.getsize(F) - 30000)); txt = f.read().decode('utf-8', 'replace')
now = datetime.datetime.now().astimezone(); rows = []; gap = False
for l in txt.splitlines():
    m = re.match(r'(\d{4}-\d\d-\d\dT[\d:.]+[+-]\d\d:\d\d) cpu=([\d.]+) top5=(\S*)', l)
    if m:
        t = datetime.datetime.fromisoformat(m[1])
        if (now - t).total_seconds() <= 182: rows.append((float(m[2]), m[3]))
    elif l.startswith('GAP') and rows: gap = True
v = [r[0] for r in rows]; mean = sum(v) / len(v) if v else 100; mx = max(v) if v else 100
acc = collections.Counter()
for _, top in rows:
    for it in top.split(','):
        if ':' in it:
            n, p = it.rsplit(':', 1); acc[n] += float(p) / max(len(rows), 1)
ok = len(v) >= 34 and mean <= float(os.environ.get('IDLE_MAX', '12')) and mx <= 60 and not gap
print(f"{now.isoformat(timespec='seconds')} n={len(v)} mean {mean:.1f} max {mx:.0f} {'IDLE' if ok else 'not idle'} busiest: " + ', '.join(f'{n} {p:.1f}' for n, p in acc.most_common(6)))
sys.exit(0 if ok else 1)
