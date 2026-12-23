# usage: faultlist.py <out file> <label>   (lock must be held by the caller) table of every file in the faultlogger folder + raw ls -l
import subprocess, sys, re, time
HDC = '<SDK>/default/openharmony/toolchains/hdc.exe'
D = '/data/log/faultlog/faultlogger'
def hd(*a):
    r = subprocess.run([HDC, '-t', '127.0.0.1:5555', *a], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
    return (r.stdout or '').replace('\r', '')
out, label = sys.argv[1], sys.argv[2]
now = hd('shell', "date '+%F %T'").strip()
ls = hd('shell', f'ls -l {D}')
names = [l.split()[-1] for l in ls.splitlines() if l.strip() and not l.startswith('total')]
rows = []
for n in sorted(names):
    head = hd('shell', f'head -60 {D}/{n}')
    def g(*keys):
        for k in keys:
            m = re.search(r'^\s*' + k + r'\s*[:=]\s*(.*)$', head, re.M)
            if m: return m.group(1).strip()
        return ''
    size = mt = ''
    for l in ls.splitlines():
        if l.split() and l.split()[-1] == n:
            p = l.split(); size = p[4]; mt = p[5] + ' ' + p[6]
    kind = n.split('-')[0]
    rows.append((n, kind, g('Module name', 'PROCESS_NAME', 'Process name'), g('Reason'), g('Fault type', 'Fault type'), g('TIMESTAMP', 'Timestamp', 'Fault time'), mt, size))
with open(out, 'w', encoding='utf-8') as f:
    f.write(f'# faultlogger listing: {label}\n# device time when listed: {now}\n# device clock = host minus 5 h; mtime = file mtime on the device; "time in file" = TIMESTAMP line of the file head\n\n')
    f.write('| name | kind | module / process | Reason line | time in file | mtime | size (bytes) |\n|:---|:---|:---|:---|:---|:---|---:|\n')
    for n, kind, mod, reason, ft, ts, mt, size in rows:
        f.write(f'| {n} | {kind} | {mod} | {reason or ft} | {ts} | {mt} | {size} |\n')
    f.write(f'\n# files: {len(rows)}\n\n# raw `ls -l {D}`:\n{ls}\n')
print(out, len(rows), 'files')
