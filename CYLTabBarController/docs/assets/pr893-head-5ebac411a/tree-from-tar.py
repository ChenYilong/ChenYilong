"""Tree hash of a git archive, computed from the tar file itself (no extraction, no working copy), compared with the commit's tree.
Every regular file gives a blob (mode 100755 if the tar header has an executable bit, else 100644), every symlink gives mode 120000
with the link target as content; the entries go into a temporary index and `git write-tree --missing-ok` returns the tree.
`git archive` on this host also changes line endings of some files (git for Windows attribute for *.bat): an entry whose blob differs
from the commit's blob is reported, and it counts as equal only if its content with CRLF turned into LF hashes to the commit's blob.
usage: py -3 -X utf8 tree-from-tar.py <archive.tar> <temporary git dir> <repo> <commit>"""
import hashlib, os, subprocess, sys, tarfile

tar_path, gd, repo, commit = sys.argv[1:5]
env = dict(os.environ, GIT_DIR=gd)
os.makedirs(gd, exist_ok=True)
subprocess.run(['git', 'init', '-q'], env=env, check=True)

def blob_sha(data):
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()

ls = subprocess.run(['git', '-C', repo, 'ls-tree', '-r', '-z', commit], check=True, capture_output=True).stdout
want = {}
for rec in ls.split(b'\0'):
    if not rec:
        continue
    meta, path = rec.split(b'\t', 1)
    mode, typ, sha = meta.decode().split(' ')
    want[path.decode('utf-8')] = (mode, sha)

raw, norm = [], []
counts = {'100644': 0, '100755': 0, '120000': 0}
diff_eol, diff_other = [], []
seen = set()
with tarfile.open(tar_path, 'r:') as tf:
    for m in tf:
        if m.isdir() or m.name == 'pax_global_header':
            continue
        if m.issym():
            data = m.linkname.encode('utf-8'); mode = '120000'
        elif m.isreg():
            data = tf.extractfile(m).read(); mode = '100755' if (m.mode & 0o111) else '100644'
        else:
            continue
        counts[mode] += 1
        seen.add(m.name)
        sha = blob_sha(data)
        raw.append('%s %s 0\t%s\n' % (mode, sha, m.name))
        nsha = sha
        w = want.get(m.name)
        if w and w[1] != sha:
            lf = blob_sha(data.replace(b'\r\n', b'\n'))
            if lf == w[1]:
                nsha = lf; diff_eol.append(m.name)
            else:
                diff_other.append(m.name)
        norm.append('%s %s 0\t%s\n' % (mode, nsha, m.name))

def tree_of(lines):
    e = dict(env, GIT_INDEX_FILE=os.path.join(gd, 'index-%d' % len(lines)))
    if os.path.exists(e['GIT_INDEX_FILE']):
        os.remove(e['GIT_INDEX_FILE'])
    subprocess.run(['git', 'update-index', '--add', '--index-info'], input=''.join(lines).encode('utf-8'), env=e, check=True)
    return subprocess.run(['git', 'write-tree', '--missing-ok'], env=e, check=True, capture_output=True, text=True).stdout.strip()

ctree = subprocess.run(['git', '-C', repo, 'rev-parse', commit + '^{tree}'], check=True, capture_output=True, text=True).stdout.strip()
tree_raw, tree_norm = tree_of(raw), tree_of(norm)
missing = sorted(set(want) - seen)
print('entries read from the tar headers: regular 100644 %d, executable 100755 %d, symlink 120000 %d (commit has %d entries, tar has %d)' % (counts['100644'], counts['100755'], counts['120000'], len(want), len(seen)))
print('tree hash computed from the tar file, bytes as archived: ' + tree_raw)
print('entries whose archived bytes differ from the commit blob only by CRLF added by git archive: %d %s' % (len(diff_eol), diff_eol))
print('entries whose archived bytes differ in any other way: %d %s; commit entries missing in the tar: %d' % (len(diff_other), diff_other[:5], len(missing)))
print('tree hash computed from the tar file, those CRLF entries read with LF: ' + tree_norm)
print('tree hash of the commit (git rev-parse %s^{tree}): %s' % (commit, ctree))
print('tree match: ' + ('yes' if tree_norm == ctree and not diff_other and not missing else 'NO'))
