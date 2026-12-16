import os, struct, sys
# find offset tables: u32 off[n], off[0]==4n, increasing, text at base+off[i] starts with ff-control or glyph code
def ok_start(d, o):
    if o + 2 > len(d): return False
    hi = d[o + 1]
    return hi in (0xff, 0x04, 0x84, 0x00, 0x08, 0x0c)
for fn in sorted(os.listdir(sys.argv[1])):
    d = open(os.path.join(sys.argv[1], fn), 'rb').read()
    p = 0
    hits = []
    while p + 8 <= len(d):
        v = struct.unpack_from('<I', d, p)[0]
        if 8 <= v <= 0x800 and v % 4 == 0:
            n = v // 4
            offs = struct.unpack_from('<%dI' % n, d, p) if p + v <= len(d) else None
            if offs and all(b > a for a, b in zip(offs, offs[1:])) and offs[-1] < 0x10000 and \
               all(ok_start(d, p + o) for o in offs) and d[p + v + 1] == 0xff:
                hits.append((p, n, p + offs[-1]))
                p += v
                continue
        p += 4
    if hits:
        print(fn, ' '.join('%X:n=%d' % (a, n) for a, n, e in hits))
