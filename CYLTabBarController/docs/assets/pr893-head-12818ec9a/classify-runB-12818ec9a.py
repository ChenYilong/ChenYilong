# usage: classify.py <raw faultlog dir> <listing file (after)> <out>   read-only classification of every faultlogger file pulled from the device
import os, re, sys
d, listing, out = sys.argv[1], sys.argv[2], sys.argv[3]
mt = {}
for l in open(listing, encoding='utf-8'):
    m = re.match(r'\| (\S+\.log) \|.*\| (\S+ \S+) \| (\d+) \|$', l.strip())
    if m: mt[m[1]] = (m[2], m[3])
def first(rx, t, flags=re.M):
    m = re.search(rx, t, flags); return m.group(1).strip() if m else ''
rows = []
for n in sorted(os.listdir(d)):
    t = open(os.path.join(d, n), encoding='utf-8', errors='replace').read()
    kind = n.split('-')[0]
    mod = first(r'^Module name:(.*)$', t) or first(r'^PROCESS_NAME:(.*)$', t)
    pid = first(r'^Pid:(\d+)', t) or first(r'^PID:(\d+)', t)
    fg = first(r'^Foreground:(.*)$', t)
    reason = first(r'^Reason:(.*)$', t) or first(r'^(Signal:.*)$', t)
    when = first(r'^Timestamp:(.*)$', t) or first(r'^TIMESTAMP:(.*)$', t)
    extra = ''
    if kind == 'appfreeze':
        blk = ''
        for m in re.finditer(r'^Tid:%s, Name:[^\n]*\n((?:#\d+ [^\n]*\n)+)' % re.escape(pid), t, re.M):
            if len(m.group(1)) > len(blk): blk = m.group(1)  # the longest stack block of the main thread
        syms = re.findall(r'\(([A-Za-z_][^()+]*)(?:\+\d+)?\)', blk) if blk else []
        libs = re.findall(r'/([A-Za-z0-9_.-]+\.so)', blk)
        key = [l for l in blk.splitlines() if re.search(r'libmeasure|MeasureTextSize|Typography::Layout|ParagraphImpl::Layout|libace_napi|ArkNativeFunctionCallBack', l)]
        extra = f"main thread (Tid {pid}) top frame in {libs[0] if libs else '?'}; libmeasure in the main-thread stack: {'yes' if 'libmeasure' in blk else 'no'}; MeasureTextSize: {'yes' if 'MeasureTextSize' in blk else 'no'}; frames in the main-thread block: {len(blk.splitlines())}"
    elif kind == 'cppcrash':
        sig = first(r'^Reason:(.*)$', t)
        thr = first(r'^Fault thread info:\s*\nTid:(\d+, Name:[^\n]*)', t)
        top = re.findall(r'^#0[0-2] pc \w+ (\S+)', t, re.M)[:3]
        extra = f"fault thread {thr}; top frames in {', '.join(top)}; process life time: {first(r'^Process life time:(.*)$', t) or '-'}"
    elif kind == 'sysfreeze':
        ev = re.findall(r'^EVENTNAME = (\S+)', t, re.M)
        extra = f"watchdog line: {first(r'^(sysfreeze:.*)$', t)}; events in the file: {', '.join(dict.fromkeys(ev))}"
    rows.append((n, kind, mod, pid, fg, reason, when, mt.get(n, ('', ''))[0], mt.get(n, ('', ''))[1], extra))
with open(out, 'w', encoding='utf-8') as f:
    f.write('# classification of every file in the device faultlogger folder (read with `hdc file recv`, nothing deleted or changed on the device)\n# device clock = host minus 5 h\n\n')
    for r in rows:
        f.write(f'{r[0]}\n    kind: {r[1]} | bundle/process: {r[2]} | pid {r[3]} | foreground: {r[4] or "-"}\n    reason line: {r[5] or "-"}\n    device time in the file: {r[6]} | file mtime: {r[7]} | size {r[8]} bytes\n    {r[9]}\n')
    from collections import Counter
    c = Counter((r[1], r[2], r[5]) for r in rows)
    f.write('\n# groups (count | kind | bundle/process | reason line)\n')
    for (k, m, rs), cnt in sorted(c.items()):
        f.write(f'{cnt} | {k} | {m} | {rs}\n')
    f.write(f'\n# files read: {len(rows)}\n')
print(len(rows), 'files')
