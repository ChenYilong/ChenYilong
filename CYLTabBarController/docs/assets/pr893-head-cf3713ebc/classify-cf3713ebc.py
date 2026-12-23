# usage: classify2.py <dir of host copies> <out file>   read-only classification of faultlog files (any kind)
import re, sys, os, glob
D, OUT = sys.argv[1], sys.argv[2]
def g(t, k, flags=re.M):
    m = re.search(r'^' + k + r'\s*[:=]\s*(.*)$', t, flags); return m.group(1).strip() if m else ''
rows = []; blocks = []
for p in sorted(glob.glob(os.path.join(D, '*.log'))):
    n = os.path.basename(p); t = open(p, encoding='utf-8', errors='replace').read()
    kind = n.split('-')[0]
    head = t[:6000]
    mod = g(head, 'Module name') or g(head, 'Process name') or g(head, 'PROCESS_NAME'); pid = g(head, 'Pid')
    ver = g(head, 'Version'); vc = g(head, 'VersionCode'); fg = g(head, 'Foreground'); build = g(head, 'Build info')
    reason = g(head, 'Reason') or g(head, 'Signal'); ts = g(t[:8000], 'TIMESTAMP') or g(t[:8000], 'Timestamp')
    summ = g(head, kind + ':')
    stack = []; thread = ''
    # main thread stack block: Tid == Pid; for cppcrash the "Fault thread info" block
    m = re.search(r'^Tid:' + re.escape(pid) + r', Name:([^\n]*)\n((?:#\d+ [^\n]*\n)+)', t, re.M) if pid else None
    if m: thread = f'Tid:{pid} Name:{m[1]} (main thread)'; stack = m[2].strip().split('\n')
    else:
        m = re.search(r'^Fault thread info:\s*\nTid:(\d+), Name:([^\n]*)\n((?:#\d+ [^\n]*\n)+)', t, re.M)
        if m: thread = f'Tid:{m[1]} Name:{m[2]} (fault thread)'; stack = m[3].strip().split('\n')
    frames = [re.sub(r'\(([0-9a-f]{32})\)$', '', re.sub(r' /(system|data)/', ' /\\1/', s)) for s in stack[:8]]
    frames = [re.sub(r'\([0-9a-f]{32}\)', '', s) for s in frames]
    lm = len(re.findall('libmeasure', t)); mt = len(re.findall('MeasureTextSize', t))
    inmain = any('libmeasure' in s or 'MeasureTextSize' in s for s in stack)
    cr = re.search(r'Current Running: start at ([^\n]*?), Event \{[^\n]*?task name = ([^,]*),', t)
    cur = f'main handler Current Running since {cr[1]}: task {cr[2]}' if cr else 'no Current Running line'
    ev = g(t, 'EVENTNAME'); msg = ''
    mm = re.search(r'^(App main thread is not response!|ability:[^\n]*|[^\n]*load timeout[^\n]*)$', t, re.M); msg = mm[0] if mm else ''
    rows.append((n, kind, ts, mod, f'{ver} / {vc}' if ver or vc else '-', reason or summ, 'yes' if inmain else ('elsewhere' if lm or mt else 'no'), lm, mt))
    blocks.append((n, kind, ts, mod, pid, ver, vc, fg, build, reason, summ, ev, msg + ('; ' + cur if kind == 'appfreeze' else ''), thread, frames, inmain, lm, mt))
o = ['# classification of the faultlog files (read from host copies of the device files, nothing was changed on the device)',
     '# device time = TIMESTAMP line of the file; device clock = host clock minus 5 h. "version / code" = Version and VersionCode lines of the file (the files carry no app hash and no build time; the only other build identifier is the OS build line).', '',
     '| file | kind | device time (TIMESTAMP) | bundle / process | version / code | reason line | libmeasure or MeasureTextSize in main-thread stack | libmeasure hits | MeasureTextSize hits (whole file) |', '|:---|:---|:---|:---|:---|:---|:---|---:|---:|']
for r in rows: o.append('| ' + ' | '.join(str(x) for x in r) + ' |')
o += ['', '## per file: header lines and the top 8 frames of the main thread (cppcrash: of the fault thread)', '']
for (n, kind, ts, mod, pid, ver, vc, fg, build, reason, summ, ev, msg, thread, frames, inmain, lm, mt) in blocks:
    o += [f'### {n}', f'kind: {kind}; device time: {ts}; bundle/process: {mod}; pid: {pid}; Version: {ver}; VersionCode: {vc}; Foreground: {fg}; OS build: {build}',
          f'Reason: {reason}; summary line: {summ}; first event: {ev}; message: {msg}', f'stack of: {thread or "none found in the file (no Tid block for the pid)"}']
    o += ['  ' + f for f in frames] or ['  (no frames)']
    o += [f'libmeasure/MeasureTextSize in the main-thread stack: {"yes" if inmain else "no"}; libmeasure hits in the file: {lm}; MeasureTextSize hits: {mt}', '']
open(OUT, 'w', encoding='utf-8').write('\n'.join(o) + '\n'); print(len(rows), 'files ->', OUT)
