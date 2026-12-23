# usage: cases.py <gate.log> <out cases.txt>  -> one "<class> | <case> <PASS|FAIL> <ms>" per line; prints the summary
import sys, re
name = cls = done = None; rows = []
for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
    s = line.strip()
    m = re.match(r'OHOS_REPORT_STATUS: (class|test|consuming)=(.*)', s)
    if m:
        if m[1] == 'class': cls = m[2]
        elif m[1] == 'test': name = m[2]
        elif done: rows.append((done[1], done[2], 'PASS' if done[0] == '0' else 'FAIL', int(m[2]))); done = None
        continue
    m = re.match(r'OHOS_REPORT_STATUS_CODE: (-?\d+)', s)
    if m and m[1] != '1': done = (m[1], cls, name)
with open(sys.argv[2], 'w', encoding='utf-8') as f:
    for c, n, r, ms in rows: f.write(f'{c} | {n} {r} {ms}\n')
print(sys.argv[1], len(rows), 'cases', sum(1 for r in rows if r[2] == 'PASS'), 'PASS', sum(1 for r in rows if r[2] == 'FAIL'), 'FAIL; over 15000 ms:', [(r[0], r[1], r[3]) for r in rows if r[3] > 15000])
print('slowest 5:'); [print('  ', r[3], r[0], '|', r[1]) for r in sorted(rows, key=lambda r: -r[3])[:5]]
