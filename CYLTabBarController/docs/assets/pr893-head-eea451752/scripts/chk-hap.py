# usage: py -3 -I chk-hap.py   Reads the sha256 of the two HAPs of the coordinator's build folder (read only) and compares them with the lines
# "sha256 <hex>  <name>  (<n> bytes)" of <LOGS>/r39/build-eea451752.out. Exit 0 = equal; 2 = a line or a file is missing (build not finished); 3 = differs. Writes hap-check-eea451752.txt.
import hashlib, re, sys, datetime
OUT = '<LOGS>/r39/build-eea451752.out'
B = '<OUT>/b-r39-eea451752/entry/build/default/outputs'
FILES = {'entry-emulator-unsigned.hap': f'{B}/emulator/entry-emulator-unsigned.hap', 'entry-ohosTest-unsigned.hap': f'{B}/ohosTest/entry-ohosTest-unsigned.hap'}
want = {}
for line in open(OUT, encoding='utf-8', errors='replace'):
    m = re.search(r'sha256 ([0-9a-f]{64})\s+(entry-[\w-]+\.hap)\s+\((\d+) bytes\)', line)
    if m:
        want[m.group(2)] = (m.group(1), int(m.group(3)))
rc = 0; lines = [f'{datetime.datetime.now().astimezone().isoformat(timespec="seconds")} HAP check against {OUT}']
for name, path in FILES.items():
    if name not in want:
        lines.append(f'MISSING line for {name} in the build output (build not finished?)'); rc = max(rc, 2); continue
    try:
        data = open(path, 'rb').read()
    except OSError as e:
        lines.append(f'MISSING file {name}: {e}'); rc = max(rc, 2); continue
    h = hashlib.sha256(data).hexdigest()
    ok = (h == want[name][0] and len(data) == want[name][1])
    lines.append(f'{"EQUAL " if ok else "DIFFERENT "} {name} file {h} {len(data)} bytes | build output {want[name][0]} {want[name][1]} bytes')
    if not ok:
        rc = 3
lines.append('RESULT ' + {0: 'OK, same files as the build output', 2: 'STOP: line or file missing', 3: 'STOP: sha256 differs from the build output'}[rc])
open('<LOGS>/r43/hap-check-eea451752.txt', 'a', encoding='utf-8').write('\n'.join(lines) + '\n')
print('\n'.join(lines)); sys.exit(rc)
