import sys
import re
import struct

b = open(
    r"C:\Program Files\Rockstar Games\Grand Theft Auto San Andreas\gta_sa.exe",
    "rb",
).read()
pe = struct.unpack_from("<I", b, 60)[0]
n = struct.unpack_from("<H", b, pe + 6)[0]
o = pe + 24 + struct.unpack_from("<H", b, pe + 20)[0]
S = [struct.unpack_from("<IIII", b, o + i * 40 + 8) for i in range(n)]


def rd(a, k):
    for vs, va, rs, rp in S:
        if va <= a - 0x400000 < va + rs:
            return b[rp + a - 0x400000 - va :][:k]


s, e = (int(x, 16) for x in sys.argv[1:3])
for l in open("dis.txt"):
    m = re.match(r"  ([0-9A-F]{8}): (.*)", l)
    if not m:
        continue
    a = int(m[1], 16)
    if a < s:
        continue
    if a > e:
        break
    t = re.sub(r"\s+", " ", m[2])
    q = re.search(r"(dword|qword) ptr ds:\[(00[0-9A-F]{6})h", t)
    if q and t[0] == "f":
        A = int(q[2], 16)
        if 0x89F000 <= A < 0x8D0000:
            r = rd(A, 8 if q[1] == "qword" else 4)
            if r:
                t += (
                    "   ; %g"
                    % struct.unpack("<d" if len(r) == 8 else "<f", r)[0]
                )
    print("%06X %s" % (a, t))
