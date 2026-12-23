"""Groups the files in the build folder that are not in the commit. usage: py -3 -X utf8 staged-groups.py <build dir> <repo> <commit>"""
import os, re, subprocess, sys
root, repo, commit = sys.argv[1:4]; HM = 'CrossPlatform/harmonyos-cyltabbar/'
want = {l[len(HM):] for l in subprocess.run(['git', '-C', repo, '-c', 'core.quotepath=false', 'ls-tree', '-r', '--name-only', commit, '--', HM], capture_output=True, check=True).stdout.decode('utf-8').splitlines()}
G = {}
for dp, dn, fn in os.walk(root):
    dn[:] = [d for d in dn if d not in ('oh_modules', 'build', '.hvigor', '.preview', 'node_modules')]
    for f in fn:
        p = os.path.relpath(os.path.join(dp, f), root).replace('\\', '/')
        if p in want: continue
        g = ('cylclassifymenu: the CollectionViewClassifyMenu module fetched at the pinned commit (scripts/fetch-classifymenu.sh)' if p.startswith('cylclassifymenu/') else
             'BuildProfile.ets written by hvigor' if p.endswith('/BuildProfile.ets') else 'oh-package-lock.json5 written by ohpm' if p.endswith('oh-package-lock.json5') else
             'hvigor logs' if re.fullmatch(r'build(-ohostest)?\.log', p) else 'other: ' + p)
        G[g] = G.get(g, 0) + 1
print('files in the build folder that are not in the commit: %d' % sum(G.values()))
for g, n in sorted(G.items(), key=lambda x: -x[1]): print('  %3d  %s' % (n, g))
