"""Compare the files on disk with the blobs of a commit, before the build touches them.
usage: py -3 -X utf8 verify-extracted.py extracted <dir> <repo> <commit> <folder in the commit>...
       py -3 -X utf8 verify-extracted.py staged <build dir> <repo> <commit> <folder in the commit that was copied to the build dir>
       py -3 -X utf8 verify-extracted.py links <dir> <repo> <commit>
"extracted" hashes every file under the folders with `git hash-object --no-filters` (bytes as they are on disk) and compares with `git ls-tree -r`.
"staged" does the same for the copy hvigor compiles; folders that ohpm and hvigor create (oh_modules, build, .hvigor, .preview) are left out.
"links" counts what tar wrote for each symlink of the commit."""
import os, subprocess, sys
mode, root, repo, commit, folders = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:]

def tree(paths):
    out = subprocess.run(['git', '-C', repo, 'ls-tree', '-r', '-z', commit, '--'] + paths, check=True, capture_output=True).stdout
    d = {}
    for rec in out.split(b'\0'):
        if rec:
            meta, p = rec.split(b'\t', 1)
            m, _, sha = meta.decode().split(' ')
            d[p.decode('utf-8')] = (m, sha)
    return d

def walk(base, skip=()):
    for dp, dn, fn in os.walk(base):
        dn[:] = [x for x in dn if x not in skip]
        for f in fn:
            yield os.path.relpath(os.path.join(dp, f), root).replace('\\', '/')

def hashes(paths):
    r = subprocess.run(['git', 'hash-object', '--no-filters', '--stdin-paths'], cwd=root, input='\n'.join(paths).encode('utf-8') + b'\n', check=True, capture_output=True)
    return dict(zip(paths, r.stdout.decode().split()))

if mode == 'links':
    links = {p: s for p, (m, s) in tree(['.']).items() if m == '120000'}
    total = sum(1 for _ in walk(root))
    dirs = files = missing = copied = 0; big = []
    for p in links:
        d = os.path.join(root, p)
        if os.path.isdir(d):
            n = sum(len(f) for _, _, f in os.walk(d)); dirs += 1; copied += n; big.append((n, p))
        elif os.path.exists(d): files += 1
        else: missing += 1
    regular = len(tree(['.'])) - len(links)
    print('files on disk after the extraction: %d. Entries of the commit: %d regular files + %d symlinks = %d' % (total, regular, len(links), regular + len(links)))
    print('what tar wrote for the %d symlinks (this host cannot create symlinks, MSYS writes a copy of the target): %d folders copied with %d files, %d single files copied, %d not written' % (len(links), dirs, copied, files, missing))
    print('%d regular + %d in copied folders + %d copied files = %d; difference to the files on disk: %d' % (regular, copied, files, regular + copied + files, total - regular - copied - files))
    for n, p in sorted(big, reverse=True)[:5]: print('  largest copied folder: %5d files  %s' % (n, p))
    sys.exit(0)

want = tree(folders)
if mode == 'staged':
    pre = folders[0].rstrip('/') + '/'
    want = {p[len(pre):]: v for p, v in want.items()}
    have = list(walk(root, ('oh_modules', 'build', '.hvigor', '.preview', 'node_modules')))
else:
    have = [f for d in folders for f in walk(os.path.join(root, d))]
h = hashes(have)
common = [p for p in have if p in want]
diff = [p for p in common if h[p] != want[p][1]]
extra = sorted(p for p in have if p not in want)
missing = sorted(p for p in want if p not in h)
print('%s: %s in the commit: %d files; on disk: %d files' % (mode, ' and '.join(folders), len(want), len(have)))
print('%s: compared %d, equal %d, different %d; in the commit but not on disk %d; on disk but not in the commit %d' % (mode, len(common), len(common) - len(diff), len(diff), len(missing), len(extra)))
for t, l in (('different', diff), ('not on disk', missing), ('not in the commit', extra)):
    for p in l[:40]: print('  %s: %s%s' % (t, p, '  ' + h[p] if p in h else ''))
    if len(l) > 40: print('  %s: ... and %d more' % (t, len(l) - 40))
