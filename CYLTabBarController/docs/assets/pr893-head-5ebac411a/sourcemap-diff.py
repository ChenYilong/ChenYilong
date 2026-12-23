"""Which source files have another mapping in the ets/sourceMaps.map of two HAPs. usage: py -3 -X utf8 sourcemap-diff.py <old.hap> <new.hap>"""
import json, sys, zipfile
a, b = (json.loads(zipfile.ZipFile(p).read('ets/sourceMaps.map')) for p in sys.argv[1:3])
print('source files in the map: old %d, new %d; only in old %s; only in new %s' % (len(a), len(b), sorted(set(a) - set(b)), sorted(set(b) - set(a))))
for k in sorted(set(a) & set(b)):
    if a[k] != b[k]: print('  other mapping: %s  (%s)' % (k, ', '.join(f for f in a[k] if a[k][f] != b[k].get(f))))
