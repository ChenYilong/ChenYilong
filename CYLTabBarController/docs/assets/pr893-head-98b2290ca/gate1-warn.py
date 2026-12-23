# usage: warn.py <build.log> <build dir prefix> -> prints counts; writes <log>.warn-full.txt (file:line:col message) and <log>.warn-nolines.txt (file message)
import re, sys
log, prefix = sys.argv[1], sys.argv[2].replace('\\', '/').rstrip('/') + '/'
txt = open(log, encoding='utf-8', errors='replace').read().replace('\r', '')
txt = re.sub(r'\x1b\[[0-9;]*m', '', txt)
lines = txt.split('\n')
full, nol, errs = set(), set(), 0
rx = re.compile(r'ArkTS:WARN File: (.+?):(\d+):(\d+)\s*$')
for i, l in enumerate(lines):
    m = rx.search(l)
    if m:
        f = m.group(1).replace('\\', '/')
        if f.startswith(prefix): f = f[len(prefix):]
        msg = (lines[i + 1].strip() if i + 1 < len(lines) else '').replace('\\', '/').replace(prefix, '')
        full.add(f'{f}:{m.group(2)}:{m.group(3)} {msg}')
        nol.add(f'{f} {msg}')
    if re.search(r'ArkTS:ERROR', l): errs += 1
open(log + '.warn-full.txt', 'w', encoding='utf-8').write('\n'.join(sorted(full)) + '\n')
open(log + '.warn-nolines.txt', 'w', encoding='utf-8').write('\n'.join(sorted(nol)) + '\n')
raw = len(re.findall(r'ArkTS:WARN File: ', txt))
from collections import Counter
print('by module (unique file:line:col+message):', dict(Counter(x.split('/')[0] if '/' in x else '?' for x in full)))
print(f'{log}: ArkTS:WARN File lines {raw}, unique file:line:col+message {len(full)}, unique file+message {len(nol)}, ArkTS:ERROR lines {errs}')
