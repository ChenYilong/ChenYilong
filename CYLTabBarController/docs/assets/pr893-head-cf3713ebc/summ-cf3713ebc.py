# usage: summ.py   cpu-sampler-cf3713ebc.txt + segments-cf3713ebc.txt -> cpu-summary-cf3713ebc.txt (mean, max, samples >= 90 %, count, longest gap per segment and per run group)
import re, datetime, collections
S = '<LOGS>/r37/cpu-sampler-cf3713ebc.txt'; G = '<LOGS>/r37/segments-cf3713ebc.txt'
rows = []; gaps = []
for l in open(S, encoding='utf-8').read().splitlines():
    m = re.match(r'(\d{4}-\d\d-\d\dT[\d:.]+[+-]\d\d:\d\d) cpu=([\d.]+) top5=(\S*) freeMB=(\d+) emu=([\d.]+)', l)
    if m: rows.append((datetime.datetime.fromisoformat(m[1]), float(m[2]), m[3], int(m[4]), float(m[5])))
    elif l.startswith('GAP'): gaps.append(l)
segs = collections.OrderedDict(); open_ = {}
for l in open(G, encoding='utf-8').read().splitlines():
    m = re.match(r'(\S+) (START|END) (\S+)', l)
    if not m: continue
    t = datetime.datetime.fromisoformat(m[1])
    if m[2] == 'START': open_[m[3]] = t
    elif m[3] in open_: segs[m[3]] = (open_.pop(m[3]), t)
def stat(sel):
    v = [r[1] for r in sel]
    if not v: return None
    ts = [r[0] for r in sel]
    lg = max([(b - a).total_seconds() for a, b in zip(ts, ts[1:])] or [0])
    return dict(n=len(v), mean=sum(v) / len(v), mx=max(v), n90=sum(x >= 90 for x in v), lg=lg, emu=sum(r[4] for r in sel) / len(sel), free=min(r[3] for r in sel), t0=ts[0], t1=ts[-1])
def line(name, st, a=None, b=None):
    if not st: return f'{name}: no samples'
    return (f"{name}: {a:%H:%M:%S} to {b:%H:%M:%S}, samples {st['n']}, mean {st['mean']:.1f} %, max {st['mx']:.0f} %, samples >= 90 %: {st['n90']}, longest gap between samples {st['lg']:.1f} s, emulator (qemu) mean {st['emu']:.1f} %, lowest free memory {st['free']} MB") if a else \
           (f"{name}: samples {st['n']}, mean {st['mean']:.1f} %, max {st['mx']:.0f} %, samples >= 90 %: {st['n90']}, longest gap {st['lg']:.1f} s, emulator mean {st['emu']:.1f} %, lowest free memory {st['free']} MB")
out = ['# CPU summary per segment of the session (total host CPU, 16 logical processors, 100 = all busy; 5 s samples of cpu-sampler-cf3713ebc.txt cut with segments-cf3713ebc.txt)', '']
for n, (a, b) in segs.items():
    out.append(line(n, stat([r for r in rows if a <= r[0] <= b]), a, b))
out.append('')
groups = {'RUN I (ohosTest attempt 1 + 30 cold starts + fast loop)': ['runI-ohosTest-attempt1', 'runI-coldstarts', 'runI-fastloop'],
          'RUN D (load running: ohosTest attempts + 30 cold starts + fast loop)': [n for n in segs if n.startswith('runD-') and ('ohosTest' in n or 'coldstarts' in n or 'fastloop' in n)]}
for g, names in groups.items():
    sel = [r for n in names if n in segs for r in rows if segs[n][0] <= r[0] <= segs[n][1]]
    stt = stat(sel)
    if stt: stt['lg'] = max(stat([r for r in rows if segs[n][0] <= r[0] <= segs[n][1]])['lg'] for n in names if n in segs)
    out.append(line('GROUP ' + g, stt))
out.append('')
st = stat(rows); out.append(line('WHOLE SAMPLER FILE', st) + f", first {st['t0']:%H:%M:%S}, last {st['t1']:%H:%M:%S}")
out.append(f'GAP lines in the sampler file: {len(gaps)}' + ''.join('\n  ' + g for g in gaps))
open('<LOGS>/r37/cpu-summary-cf3713ebc.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\n'); print('\n'.join(out))
