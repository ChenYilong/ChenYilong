# usage: pollsum.py <raw file> <summary out>   summary of a countdown poll raw log. The layout is read somewhere INSIDE each call (the dump is the first thing the call does, about 0.4 s of 0.7 s in), so a reading is bounded by the call start and the call end.
import re, sys, datetime
raw, out = sys.argv[1], sys.argv[2]
L = open(raw, encoding='utf-8').read().splitlines()
hd = [l for l in L if l.startswith('#')]; S = []
for l in L:
    m = re.match(r"(\d+) (\S+) (\S+) \+\s*(-?[\d.]+) (None|'[^']*') (None|'[^']*')", l)
    if m: S.append((int(m[1]), datetime.datetime.fromisoformat(m[2]), datetime.datetime.fromisoformat(m[3]), float(m[4]), None if m[5] == 'None' else m[5][1:-1]))
tap = re.search(r'Start tap call began (\S+) and returned (\S+) \(latency ([\d.]+) s\)', hd[1])
t0 = datetime.datetime.fromisoformat(tap[1]); rel = lambda t: (t - t0).total_seconds()
good = [s for s in S if s[4] is not None]
ends = sorted(s[2] for s in good); span = rel(ends[-1]) - rel(ends[0])
gaps = [(b - a).total_seconds() for a, b in zip(ends, ends[1:])]
o = [f'# {hd[0][2:]}', f'samples {len(S)} ({len(good)} readable), rate {len(good) / span:.2f} samples/s over {span:.1f} s (call ends), mean call time {sum((s[2] - s[1]).total_seconds() for s in good) / len(good):.2f} s, longest gap between two call ends {max(gaps):.2f} s, shortest {min(gaps):.2f} s',
     f'Start tap: call began {tap[1]}, returned {tap[2]} (latency {tap[3]} s); times below are seconds after the call began.', '',
     'reading | first call that saw it (start .. end) | last call that saw it (start .. end) | calls | readout is true for at least | at most']
seq = []
for s in good:
    if not seq or seq[-1][0] != s[4]: seq.append([s[4], [s]])
    else: seq[-1][1].append(s)
for i, (v, ss) in enumerate(seq):
    a, b = ss[0], ss[-1]
    lo = rel(b[1]) - rel(a[2]); lo = max(lo, 0)
    prev = seq[i - 1][1][-1] if i else None; nxt = seq[i + 1][1][0] if i + 1 < len(seq) else None
    hi = (rel(nxt[2]) - rel(prev[1])) if prev and nxt else float('nan')
    o.append(f"'{v}' | +{rel(a[1]):.2f} .. +{rel(a[2]):.2f} | +{rel(b[1]):.2f} .. +{rel(b[2]):.2f} | {len(ss)} | {lo:.2f} s | {'' if hi != hi else f'{hi:.2f} s'}")
o += ['', 'Item text (non-empty texts inside the item box cyl-all-p2-countdown): ' + ', '.join(sorted(set(re.findall(r"(None|'[^']*')$", '\n'.join(L), re.M)))) + ' (the layout dump does not expose the item text; the picture countdown-state1-running shows it: "5 s left")']
open(out, 'w', encoding='utf-8').write('\n'.join(o) + '\n'); print('\n'.join(o))
