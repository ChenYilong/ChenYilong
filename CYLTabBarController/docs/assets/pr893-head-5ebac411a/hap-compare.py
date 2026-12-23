"""Compare the zip entries of two HAP files. usage: py -3 -X utf8 hap-compare.py <old.hap> <new.hap> [out dir for the differing entries]"""
import hashlib, os, sys, zipfile
a, b = zipfile.ZipFile(sys.argv[1]), zipfile.ZipFile(sys.argv[2])
A = {i.filename: i for i in a.infolist()}; B = {i.filename: i for i in b.infolist()}
sa, sb = os.path.getsize(sys.argv[1]), os.path.getsize(sys.argv[2])
print('old %d bytes, %d entries; new %d bytes, %d entries; size difference %+d' % (sa, len(A), sb, len(B), sb - sa))
print('only in old: %s; only in new: %s' % (sorted(set(A) - set(B)), sorted(set(B) - set(A))))
diff = []; order = [i.filename for i in a.infolist()] == [i.filename for i in b.infolist()]
sumc = 0
for n in sorted(set(A) & set(B)):
    x, y = A[n], B[n]
    if x.CRC != y.CRC or x.file_size != y.file_size or a.read(n) != b.read(n):
        diff.append(n); d = y.compress_size - x.compress_size; sumc += d
        print('differs: %s  uncompressed %d -> %d (%+d), in the zip %d -> %d (%+d), sha256 %s -> %s' % (n, x.file_size, y.file_size, y.file_size - x.file_size, x.compress_size, y.compress_size, d, hashlib.sha256(a.read(n)).hexdigest()[:16], hashlib.sha256(b.read(n)).hexdigest()[:16]))
same = len(set(A) & set(B)) - len(diff)
other = [n for n in set(A) & set(B) if n not in diff and A[n].compress_size != B[n].compress_size]
print('equal entries: %d, different entries: %d; same entry order: %s; equal content but other compressed size: %d' % (same, len(diff), order, len(other)))
print('size difference explained by the differing entries: %+d of %+d; the rest (%+d) is zip headers and padding' % (sumc, sb - sa, sb - sa - sumc))
if len(sys.argv) > 3:
    for n in diff:
        for tag, z in (('old', a), ('new', b)):
            p = os.path.join(sys.argv[3], tag, n.replace('/', '__')); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(z.read(n))
