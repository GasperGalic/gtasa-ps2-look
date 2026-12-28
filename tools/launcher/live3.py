import struct
import ctypes
from ctypes import wintypes as w

from tools.launcher.pk import h, k, rd, wr

k.VirtualAllocEx.restype = ctypes.c_void_p
k.VirtualAllocEx.argtypes = [
    w.HANDLE,
    ctypes.c_void_p,
    ctypes.c_size_t,
    w.DWORD,
    w.DWORD,
]
m = k.VirtualAllocEx(h, None, 4096, 0x3000, 0x40)
assert m
F = lambda v: struct.pack("<f", v)
D = lambda v: struct.pack("<I", v)


def rel(op, at, to):
    return op + struct.pack("<i", to - at - 5)


wr(m + 0x800, bytes([0, 0, 0, 255]) + F(320.0))
moon = m
wr(
    moon,
    bytes.fromhex("8b442414894424 10".replace(" ", ""))
    + rel(b"\xe9", moon + 8, 0x7533F0),
)
sp = m + 0x100
c = b"\x51\x68" + D(m + 0x800) + bytes.fromhex("ff74240c")
c += (
    rel(b"\xe8", sp + len(c), 0x756E80)
    + bytes.fromhex("83c408598b442404")
    + b"\xc7\x00"
    + F(320.0)
    + b"\xc7\x40\x08"
    + F(2240.0)
)
c += rel(b"\xe9", sp + len(c), 0x7576D0)
wr(sp, c)
bar = m + 0x200
c = (
    bytes.fromhex("d9442404")
    + b"\xd8\x05"
    + D(m + 0x804)
    + bytes.fromhex("d95c2404")
)
c += rel(b"\xe9", bar + len(c), 0x7579F0)
wr(bar, c)
for at, old, new in (
    (0x72B744, 0x7533F0, moon),
    (0x59C323, 0x7576D0, sp),
    (0x59C341, 0x7576D0, sp),
    (0x59C77B, 0x7579F0, bar),
):
    assert rd(at, 5) == rel(b"\xe8", at, old), hex(at)
    wr(at, rel(b"\xe8", at, new))
print("patched")
