import bisect
import re
import struct
import sys

sys.argv = [sys.argv[0], *sys.argv[1:]]
import ctypes
from ctypes import wintypes as w

k = ctypes.WinDLL("kernel32")
k.OpenProcess.restype = w.HANDLE
k.ReadProcessMemory.argtypes = k.WriteProcessMemory.argtypes = [
    w.HANDLE,
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.c_size_t,
    ctypes.c_void_p,
]
k.VirtualProtectEx.argtypes = [
    w.HANDLE,
    ctypes.c_void_p,
    ctypes.c_size_t,
    w.DWORD,
    ctypes.c_void_p,
]
h = k.OpenProcess(0x0438, False, int(sys.argv[1]))
assert h


def rd(a):
    s = ctypes.create_string_buffer(4)
    assert k.ReadProcessMemory(h, a, s, 4, None)
    return struct.unpack("<I", s.raw)[0]


def wr(a, v):
    o = w.DWORD()
    d = struct.pack("<I", v)
    k.VirtualProtectEx(h, a, 4, 0x40, ctypes.byref(o))
    assert k.WriteProcessMemory(h, a, d, 4, None)
    k.VirtualProtectEx(h, a, 4, o, ctypes.byref(o))


R = [
    int(x, 16)
    for x in re.findall(
        r"0x[0-9A-F]+", open("plugin-launcher/hudrefs.h").read()
    )
]
try:
    P = int(open("plug_%s.txt" % sys.argv[1]).read())
except OSError:
    P = rd(R[0])
    assert P != 0x8A1A88
    open("plug_%s.txt" % sys.argv[1], "w").write(str(P))
L = open("dis.txt").read().split("\n")
st = [
    int(L[i][2:10], 16)
    for i in range(1, len(L))
    if L[i - 1].endswith("int         3")
    and L[i][:2] == "  "
    and not L[i].endswith("int         3")
]
want = [int(x, 16) for x in sys.argv[3].split(",")]
n = 0
for r in R:
    if st[bisect.bisect_right(st, r) - 1] in want:
        wr(r, P if sys.argv[2] == "on" else 0x8A1A88)
        n += 1
print(sys.argv[2], n)
