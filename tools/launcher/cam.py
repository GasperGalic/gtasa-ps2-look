import ctypes
import math
import struct
import sys
from ctypes import wintypes as w

k = ctypes.WinDLL("kernel32")
k.OpenProcess.restype = w.HANDLE
k.ReadProcessMemory.argtypes = [
    w.HANDLE,
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.c_size_t,
    ctypes.c_void_p,
]
h = k.OpenProcess(0x410, False, int(sys.argv[1]))


def f(a):
    s = ctypes.create_string_buffer(4)
    k.ReadProcessMemory(h, a, s, 4, None)
    return struct.unpack("<f", s.raw)[0]


def u(a):
    s = ctypes.create_string_buffer(4)
    k.ReadProcessMemory(h, a, s, 4, None)
    return struct.unpack("<I", s.raw)[0]


print(
    "drawFOV",
    round(f(0x94BC04), 2),
    "aspect",
    round(f(0xCCDF30), 3),
    "LODmult",
    round(f(0xBFB538), 3),
    "gen",
    round(f(0xBFB53C), 3),
    "crosshair",
    round(f(0xBFB050), 3),
    round(f(0xBFB054), 3),
)
print(
    "veh hi m",
    round(math.sqrt(f(0xD1304C)), 1),
    "veh normal m",
    round(math.sqrt(f(0xD13048)), 1),
    "fade m",
    round(math.sqrt(f(0xD13044)), 1),
    "stream",
    u(0x913074) >> 20,
    "used MB",
    round(u(0x95B898) / 1048576, 1),
)
