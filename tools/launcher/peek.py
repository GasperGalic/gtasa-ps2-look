import ctypes
import struct
import sys
from ctypes import wintypes as w

k = ctypes.WinDLL("kernel32", use_last_error=True)
k.OpenProcess.restype = w.HANDLE
k.ReadProcessMemory.argtypes = [
    w.HANDLE,
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.c_size_t,
    ctypes.c_void_p,
]
h = k.OpenProcess(0x0410, False, int(sys.argv[1]))
if not h:
    sys.exit("OpenProcess failed %d" % ctypes.get_last_error())


def rd(a, n):
    b = ctypes.create_string_buffer(n)
    if not k.ReadProcessMemory(h, a, b, n, None):
        return None
    return b.raw


for name, a in (
    ("memoryAvailable", 0x913074),
    ("vehiclesDesired", 0x913078),
    ("memoryUsed", 0x95B898),
):
    v = rd(a, 4)
    print(name, struct.unpack("<I", v)[0] if v else "unreadable")
c = rd(0x5D9BE0, 8)
print("code", c.hex() if c else "unreadable", "expected 558bec51535668 08")
