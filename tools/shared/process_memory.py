import ctypes
import struct
from ctypes import wintypes

QUERY_READ_WRITE = 0x0438
MODULES_32_BIT, MODULE_LIMIT, PATH_LIMIT = 1, 1024, 1024


class MemoryCounters(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD),
        ("page_faults", wintypes.DWORD),
        ("peak_working_set", ctypes.c_size_t),
        ("working_set", ctypes.c_size_t),
        ("peak_paged_pool", ctypes.c_size_t),
        ("paged_pool", ctypes.c_size_t),
        ("peak_other_pool", ctypes.c_size_t),
        ("other_pool", ctypes.c_size_t),
        ("page_file", ctypes.c_size_t),
        ("peak_page_file", ctypes.c_size_t),
    ]


class MemoryRegion(ctypes.Structure):
    _fields_ = [
        ("base", ctypes.c_ulonglong),
        ("allocation_base", ctypes.c_ulonglong),
        ("allocation_protection", wintypes.DWORD),
        ("alignment", wintypes.DWORD),
        ("size", ctypes.c_ulonglong),
        ("state", wintypes.DWORD),
        ("protection", wintypes.DWORD),
        ("kind", wintypes.DWORD),
        ("padding", wintypes.DWORD),
    ]


class ProcessMemory:
    def __init__(self, process_id: int) -> None:
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.OpenProcess.restype = wintypes.HANDLE

        handle = self.kernel.OpenProcess(QUERY_READ_WRITE, False, process_id)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())

        self.handle = wintypes.HANDLE(handle)

    def read(self, address: int, size: int) -> bytes:
        data = ctypes.create_string_buffer(size)
        source = ctypes.c_void_p(address)
        count = ctypes.c_size_t(size)

        if not self.kernel.ReadProcessMemory(
            self.handle, source, data, count, None
        ):
            raise OSError(f"Cannot read {size} bytes at {address:#x}")

        return data.raw

    def write(self, address: int, data: bytes) -> None:
        target = ctypes.c_void_p(address)
        count = ctypes.c_size_t(len(data))

        if not self.kernel.WriteProcessMemory(
            self.handle, target, data, count, None
        ):
            raise OSError(f"Cannot write {len(data)} bytes at {address:#x}")

    def number(self, address: int, size: int = 4) -> int:
        return int.from_bytes(self.read(address, size), "little")

    def floats(self, address: int, count: int) -> tuple[float, ...]:
        return struct.unpack(f"<{count}f", self.read(address, 4 * count))

    def write_floats(self, address: int, *values: float) -> None:
        self.write(address, struct.pack(f"<{len(values)}f", *values))

    def loaded_files(self) -> list[str]:
        modules = (wintypes.HMODULE * MODULE_LIMIT)()
        needed = wintypes.DWORD()
        if not self.kernel.K32EnumProcessModulesEx(
            self.handle,
            modules,
            wintypes.DWORD(ctypes.sizeof(modules)),
            ctypes.byref(needed),
            wintypes.DWORD(MODULES_32_BIT),
        ):
            raise ctypes.WinError(ctypes.get_last_error())

        names = []
        count = needed.value // ctypes.sizeof(wintypes.HMODULE)
        for module in modules[:count]:
            name = ctypes.create_unicode_buffer(PATH_LIMIT)
            self.kernel.K32GetModuleFileNameExW(
                self.handle, wintypes.HMODULE(module), name, PATH_LIMIT
            )
            names.append(name.value)

        return names

    def private_megabytes(self) -> int:
        counters = MemoryCounters()
        counters.size = ctypes.sizeof(counters)
        self.kernel.K32GetProcessMemoryInfo(
            self.handle, ctypes.byref(counters), counters.size
        )

        return int(counters.page_file) // 1_000_000

    def free_megabytes(self, address_limit: int) -> tuple[int, int]:
        free_state = 0x10000
        region = MemoryRegion()
        address = total = largest = 0

        while address < address_limit and self.kernel.VirtualQueryEx(
            self.handle,
            ctypes.c_void_p(address),
            ctypes.byref(region),
            ctypes.c_size_t(ctypes.sizeof(region)),
        ):
            if region.state == free_state:
                total += region.size
                largest = max(largest, region.size)

            address = region.base + region.size

        return total >> 20, largest >> 20
