"""Read and write .riv files (object stream), using the type table from OpenRive (MIT).

usage: python3 -I riv.py <file.riv>   prints the objects
"""
import json, os, struct, sys

SCHEMA = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "riv_schema.json")))
TYPES = {t[1]: t for t in SCHEMA}                      # typeKey -> entry
NAMES = {t[0]: t for t in SCHEMA}
PROPS = {p[1]: (p[0], p[2]) for t in SCHEMA for p in t[3]}  # key -> (name, type)


def own_props(name):
    out = {}
    while name:
        t = NAMES[name]
        out.update({p[0]: p[1] for p in t[3]})
        name = t[2]
    return out


def read_uint(b, i):
    v = s = 0
    while True:
        x = b[i]; i += 1
        v |= (x & 127) << s; s += 7
        if not x & 128:
            return v, i


def uint(n):
    out = bytearray()
    while True:
        x, n = n & 127, n >> 7
        out.append(x | (128 if n else 0))
        if not n:
            return bytes(out)


class Obj:
    def __init__(self, type_name, **props):
        self.type, self.p, self.raw = type_name, dict(props), None

    def __repr__(self):
        show = {k: ("<%d bytes>" % len(v) if isinstance(v, bytes) else v) for k, v in self.p.items()}
        return "%s %s" % (self.type, show)

    def encode(self):
        if self.raw is not None:
            return self.raw
        keys = own_props(self.type)
        out = bytearray(uint(NAMES[self.type][1]))
        for name, value in self.p.items():
            key = keys[name]
            kind = PROPS[key][1]
            out += uint(key)
            if kind in ("uint", "id"):
                out += uint(value)
            elif kind == "bool":
                out.append(1 if value else 0)
            elif kind == "double":
                out += struct.pack("<f", value)
            elif kind == "color":
                out += struct.pack("<I", value)
            elif kind == "string":
                value = value.encode(); out += uint(len(value)) + value
            else:
                out += uint(len(value)) + value
        return bytes(out + b"\0")

    def set(self, **props):
        self.p.update(props); self.raw = None


def load(data):
    """-> (header bytes, [Obj]); unchanged objects keep their original bytes."""
    assert data[:4] == b"RIVE"
    i = 4
    for _ in range(3):
        _, i = read_uint(data, i)
    toc = []
    while True:
        k, i = read_uint(data, i)
        if not k:
            break
        toc.append(k)
    i += 4 * ((len(toc) + 3) // 4)
    header, objs = data[:i], []
    while i < len(data):
        start = i
        t, i = read_uint(data, i)
        o = Obj(TYPES[t][0])
        while True:
            key, i = read_uint(data, i)
            if not key:
                break
            name, kind = PROPS[key]
            if kind in ("uint", "id"):
                v, i = read_uint(data, i)
            elif kind == "bool":
                v, i = bool(data[i]), i + 1
            elif kind == "double":
                v, i = struct.unpack_from("<f", data, i)[0], i + 4
            elif kind == "color":
                v, i = struct.unpack_from("<I", data, i)[0], i + 4
            else:
                n, i = read_uint(data, i)
                v, i = data[i:i + n], i + n
                if kind == "string":
                    v = v.decode()
            o.p[name] = v
        o.raw = data[start:i]
        objs.append(o)
    return header, objs


def dump(header, objs):
    return header + b"".join(o.encode() for o in objs)


if __name__ == "__main__":
    header, objs = load(open(sys.argv[1], "rb").read())
    assert dump(header, objs) == open(sys.argv[1], "rb").read()
    for n, o in enumerate(objs):
        print(n, o)
