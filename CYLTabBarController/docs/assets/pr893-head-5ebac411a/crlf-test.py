"""How much larger does a HAP get when the text files of the source tree have CRLF line ends? Reads a HAP built from LF files.
usage: py -3 -X utf8 crlf-test.py <hap built from LF sources> <commit> <repo>"""
import subprocess, sys, zipfile, zlib
hap, commit, repo = sys.argv[1:4]
z = zipfile.ZipFile(hap)
ls = subprocess.run(['git','-C',repo,'ls-tree','-r','-z',commit,'--','CrossPlatform/harmonyos-cyltabbar'],check=True,capture_output=True).stdout
blobs = {}
for r in ls.split(b'\0'):
    if r:
        m,p = r.split(b'\t',1); blobs.setdefault(m.decode().split(' ')[2],[]).append(p.decode())
import hashlib
def sha(d): return hashlib.sha1(b'blob %d\0'%len(d)+d).hexdigest()
def defl(d,l=-1):
    c=zlib.compressobj(l,zlib.DEFLATED,-15); return len(c.compress(d)+c.flush())
tot=cr=0; n=0
for i in z.infolist():
    d=z.read(i)
    if sha(d) in blobs and b'\0' not in d[:8000] and b'\n' in d:
        w=d.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'); k=len(w)-len(d)
        if not k: continue
        n+=1; cr+=k
        delta = k if i.compress_type==0 else defl(w)-defl(d)
        tot+=delta
        print('%-90s %s lines %5d  in the zip %+d'%(i.filename[-90:], 'stored' if i.compress_type==0 else 'deflated', k, delta))
print('text files copied into the HAP unchanged: %d; carriage returns that CRLF adds: %d; HAP size change (zip padding not counted): %+d'%(n,cr,tot))
from collections import Counter
print('compression types:', Counter(i.compress_type for i in z.infolist()), 'entries by top folder:', Counter(i.filename.split('/')[0] for i in z.infolist()))
