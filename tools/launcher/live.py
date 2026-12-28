import bisect
import ctypes
import os
import struct
import sys
from ctypes import wintypes as w

from tools.launcher.consts import f2v, find

k = ctypes.WinDLL("kernel32", use_last_error=True)
k.OpenProcess.restype = w.HANDLE
k.VirtualAllocEx.restype = ctypes.c_void_p
k.VirtualAllocEx.argtypes = [
    w.HANDLE,
    ctypes.c_void_p,
    ctypes.c_size_t,
    w.DWORD,
    w.DWORD,
]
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
assert h, ctypes.get_last_error()


def rd(a, n):
    s = ctypes.create_string_buffer(n)
    assert k.ReadProcessMemory(h, a, s, n, None), hex(a)
    return s.raw


def wr(a, d):
    o = w.DWORD()
    assert k.VirtualProtectEx(h, a, len(d), 0x40, ctypes.byref(o))
    assert k.WriteProcessMemory(h, a, d, len(d), None)
    k.VirtualProtectEx(h, a, len(d), o, ctypes.byref(o))


f = "cave_%s.txt" % sys.argv[1]
if os.path.exists(f):
    cave = int(open(f).read())
else:
    cave = k.VirtualAllocEx(h, None, 4096, 0x3000, 4)
    open(f, "w").write(str(cave))
W, H = struct.unpack("<ii", rd(0xCA2DB0, 8))
wide = 640.0 * (W / H) / (4 / 3)
wr(cave, struct.pack("<d", wide))
print("screen", W, H, "width base", wide, "cave", hex(cave))
L = open("dis.txt").read().split("\n")
st = [
    int(L[i][2:10], 16)
    for i in range(1, len(L))
    if L[i - 1].endswith("int         3")
    and L[i][:2] == "  "
    and not L[i].endswith("int         3")
]
refs = [f2v(x) for x in find(struct.pack("<I", 0x8A1A88), 0x400, 0x49CE00)]
want = [int(x, 16) for x in sys.argv[3].split(",")]
n = 0
for r in refs:
    if st[bisect.bisect_right(st, r) - 1] in want:
        cur = struct.unpack("<I", rd(r, 4))[0]
        assert cur in (0x8A1A88, cave), (hex(r), hex(cur))
        wr(r, struct.pack("<I", cave if sys.argv[2] == "on" else 0x8A1A88))
        n += 1
print("patched", n)
