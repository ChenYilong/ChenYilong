# usage: summ.py   cpu-sampler-eea451752.txt + segments-eea451752.txt -> cpu-summary-eea451752.txt (mean, max, samples >= 90 %, count, longest gap per segment and per block group)
# and cpu-samples-<segment>-eea451752.txt (the raw sampler lines of EVERY segment, also of a segment that never got its END line = a hanging attempt: it runs to the last sample).
# Groups are reported apart: A1 (a-cur-*), A2 (a-cls-*), B (b-quiet-*), C (C-frames). Env R43_SAMPLER, R43_SEGMENTS, R43_OUTDIR override the paths (used by the dry run on sample text).
import re, datetime, collections, os
D = os.environ.get('R43_OUTDIR', '<LOGS>/r43')
S = os.environ.get('R43_SAMPLER', '<LOGS>/r43/cpu-sampler-eea451752.txt'); G = os.environ.get('R43_SEGMENTS', '<LOGS>/r43/segments-eea451752.txt')
RUN_A_ATTEMPT3 = 54.6      # mean of run A attempt 3 on 12818ec9a: an attempt under load must reach this to count as "run A load or above"
rows = []; gaps = []; raw = []
for l in open(S, encoding='utf-8').read().splitlines():
    m = re.match(r'(\d{4}-\d\d-\d\dT[\d:.]+[+-]\d\d:\d\d) cpu=([\d.]+) top5=(\S*) freeMB=(\d+) emu=([\d.]+)', l)
    if m: rows.append((datetime.datetime.fromisoformat(m[1]), float(m[2]), m[3], int(m[4]), float(m[5]))); raw.append(l)
    elif l.startswith('GAP'): gaps.append(l)
segs = collections.OrderedDict(); open_ = collections.OrderedDict(); unterminated = []
for l in open(G, encoding='utf-8').read().splitlines():
    m = re.match(r'(\S+) (START|END) (\S+)', l)
    if not m: continue
    t = datetime.datetime.fromisoformat(m[1])
    if m[2] == 'START': open_[m[3]] = t
    elif m[3] in open_: segs[m[3]] = (open_.pop(m[3]), t)
last = rows[-1][0] if rows else None
for n, a in open_.items():            # START without END: the attempt hung or the script died; keep its samples up to the last one
    segs[n] = (a, last); unterminated.append(n)
def sel(a, b): return [r for r in rows if a <= r[0] <= b]
def stat(s):
    v = [r[1] for r in s]
    if not v: return None
    ts = [r[0] for r in s]
    lg = max([(b - a).total_seconds() for a, b in zip(ts, ts[1:])] or [0])
    return dict(n=len(v), mean=sum(v) / len(v), mx=max(v), n90=sum(x >= 90 for x in v), lg=lg, emu=sum(r[4] for r in s) / len(s), free=min(r[3] for r in s), t0=ts[0], t1=ts[-1])
def line(name, st, a=None, b=None, note=''):
    if not st: return f'{name}: no samples{note}'
    head = f"{name}: {a:%H:%M:%S} to {b:%H:%M:%S}, " if a else f'{name}: '
    return head + f"samples {st['n']}, mean {st['mean']:.1f} %, max {st['mx']:.0f} %, samples >= 90 %: {st['n90']}, longest gap between samples {st['lg']:.1f} s, emulator (qemu) mean {st['emu']:.1f} %, lowest free memory {st['free']} MB{note}"
out = ['# CPU summary per segment (total host CPU, 16 logical processors, 100 = all busy; 5 s samples of cpu-sampler-eea451752.txt cut with segments-eea451752.txt)', '']
for n, (a, b) in segs.items():
    note = '  [NO END LINE: the segment runs to the last sample (hanging attempt or dead script)]' if n in unterminated else ''
    st = stat(sel(a, b))
    if re.match(r'(a-cur|a-cls|b-quiet)-\d+$', n) and st:
        note += f"  [{'>= ' if st['mean'] >= RUN_A_ATTEMPT3 else 'BELOW '}run A attempt 3 ({RUN_A_ATTEMPT3} %)]" if n.startswith('a-') else ''
    out.append(line(n, st, a, b, note))
    open(f'{D}/cpu-samples-{n}-eea451752.txt', 'w', encoding='utf-8').write('\n'.join(l for l, r in zip(raw, rows) if a <= r[0] <= b) + '\n')
out.append('')
for g, pat in (('A1 whole ohosTest, commit order, under load', r'a-cur-\d+$'), ('A2 -s class CYLTagListFirstMeasure, under load', r'a-cls-\d+$'), ('B one attempt, quiet computer, no load added', r'b-quiet-\d+$'), ('C frames', r'C-frames$')):
    names = [n for n in segs if re.match(pat, n)]
    s = [r for n in names for r in sel(*segs[n])]
    st = stat(s)
    if st: st['lg'] = max(stat(sel(*segs[n]))['lg'] for n in names if stat(sel(*segs[n])))
    out.append(line(f'GROUP {g} ({len(names)} segments: {", ".join(names)})', st))
out.append('')
st = stat(rows)
if st: out.append(line('WHOLE SAMPLER FILE', st) + f", first {st['t0']:%H:%M:%S}, last {st['t1']:%H:%M:%S}")
out.append(f'GAP lines in the sampler file: {len(gaps)}' + ''.join('\n  ' + g for g in gaps))
open(f'{D}/cpu-summary-eea451752.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\n'); print('\n'.join(out))
