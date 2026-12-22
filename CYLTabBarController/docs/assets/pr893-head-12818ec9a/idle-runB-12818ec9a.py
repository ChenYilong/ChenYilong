# usage: idle.py <label>   3 minutes of CPU samples (5 s), requires mean <= 25 % and no sample > 60 %; logs the top CPU users (names only) over the window
import subprocess, sys, re, time, json, datetime
label = sys.argv[1]
def snap():
    r = subprocess.run(['powershell', '-NoProfile', '-Command', "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-Process | Group-Object Name | ForEach-Object { '{0}|{1}' -f $_.Name, (($_.Group | Measure-Object CPU -Sum).Sum) }"], capture_output=True, text=True, encoding='utf-8', errors='replace')
    d = {}
    for l in r.stdout.splitlines():
        if '|' in l:
            n, c = l.rsplit('|', 1)
            try: d[n] = float(c)
            except ValueError: pass
    return d
a = snap(); t0 = time.time()
r = subprocess.run(['typeperf', r'\Processor(_Total)\% Processor Time', '-si', '5', '-sc', '36'], capture_output=True, text=True, encoding='utf-8', errors='replace')
b = snap(); dt = time.time() - t0
v = [float(m.group(1)) for l in r.stdout.splitlines() for m in [re.match(r'"[^"]+","([0-9.]+)"', l)] if m]
ncpu = int(subprocess.run(['powershell', '-NoProfile', '-Command', '(Get-CimInstance Win32_ComputerSystem).NumberOfLogicalProcessors'], capture_output=True, text=True).stdout.strip() or 1)
top = sorted(((b[n] - a.get(n, 0)) / dt / ncpu * 100, n) for n in b if b[n] - a.get(n, 0) > 0)[-8:][::-1]
mean = sum(v) / len(v) if v else 100; mx = max(v) if v else 100
ok = bool(v) and mean <= 25 and mx <= 60
line = f"{datetime.datetime.now().isoformat(timespec='seconds')} {label}: {len(v)} samples, mean {mean:.1f} %, max {mx:.0f} %, over 60 %: {sum(x>60 for x in v)} -> {'IDLE' if ok else 'NOT IDLE'}; samples: {[round(x) for x in v]}"
if not ok:
    c = subprocess.run(['powershell', '-NoProfile', '-Command', "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $n=(Get-CimInstance Win32_ComputerSystem).NumberOfLogicalProcessors; (Get-Counter '\\Process(*)\\% Processor Time' -SampleInterval 5 -MaxSamples 1).CounterSamples | Where-Object { $_.InstanceName -notin '_total','idle' } | Sort-Object CookedValue -Descending | Select-Object -First 8 | ForEach-Object { '{0} {1:N1}' -f $_.InstanceName, ($_.CookedValue/$n) }"], capture_output=True, text=True, encoding='utf-8', errors='replace')
    line += '\n    instantaneous top CPU users in a 5 s sample after the window (process instance name, % of all CPUs): ' + ', '.join(c.stdout.split('\n')[:8]).replace('\r', '')
    line += '\n    top CPU users over the window (process name, % of all CPUs): ' + ', '.join(f'{n} {p:.1f}' for p, n in top)
print(line)
open('<LOGS>b/idle-checks-runB-12818ec9a.txt', 'a', encoding='utf-8').write(line + '\n')
sys.exit(0 if ok else 1)
