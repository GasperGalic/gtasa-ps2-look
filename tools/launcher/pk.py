import ctypes
import struct
import sys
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
h = k.OpenProcess(0x438, False, int(sys.argv[1]))


def rd(a, n=4):
    s = ctypes.create_string_buffer(n)
    assert k.ReadProcessMemory(h, a, s, n, None), hex(a)
    return s.raw


def wr(a, d):
    o = w.DWORD()
    k.VirtualProtectEx(h, a, len(d), 0x40, ctypes.byref(o))
    assert k.WriteProcessMemory(h, a, d, len(d), None)
    k.VirtualProtectEx(h, a, len(d), o, ctypes.byref(o))


if __name__ == "__main__":
    a = int(sys.argv[3], 16)
    if sys.argv[2] == "r":
        for i in range(int(sys.argv[4]) if len(sys.argv) > 4 else 1):
            v = rd(a + i * 4)
            print(
                hex(a + i * 4),
                v.hex(),
                struct.unpack("<I", v)[0],
                struct.unpack("<f", v)[0],
            )
    else:
        wr(a, struct.pack("<I", int(sys.argv[4], 16)))
