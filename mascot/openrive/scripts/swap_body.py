"""Copy a .riv with one embedded PNG replaced; every other byte is kept.

usage: python3 -I swap_body.py <in.riv> <old.png> <new.png> <out.riv>   (refuses to overwrite)
"""
import struct, sys


def varuint(n):
    out = bytearray()
    while True:
        b, n = n & 127, n >> 7
        out.append(b | (128 if n else 0))
        if not n:
            return bytes(out)


src, old, new, out = sys.argv[1:]
data, a, b = (open(p, "rb").read() for p in (src, old, new))
assert a[16:24] == b[16:24], "image size differs: %r" % (struct.unpack(">II", b[16:24]),)
assert data.count(a) == 1, "old image must be embedded exactly once"
i = data.index(a)
head = varuint(len(a))
assert data[i - len(head):i] == head, "unexpected length prefix"
with open(out, "xb") as f:
    f.write(data[:i - len(head)] + varuint(len(b)) + b + data[i + len(a):])
