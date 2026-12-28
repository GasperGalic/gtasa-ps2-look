#pragma once
#include <windows.h>

namespace SanAndreas10 {
const DWORD ImageBase = 0x400000;
const DWORD ExeTimestamp = 0x427101CA;

template <typename T>
volatile T& At(DWORD address) {
  return *(volatile T*)address;
}

inline bool IsRunning() {
  if (GetModuleHandleA(NULL) != (HMODULE)ImageBase) return false;

  IMAGE_DOS_HEADER* dos = (IMAGE_DOS_HEADER*)ImageBase;
  IMAGE_NT_HEADERS* nt = (IMAGE_NT_HEADERS*)(ImageBase + dos->e_lfanew);

  return nt->FileHeader.TimeDateStamp == ExeTimestamp;
}

inline bool OverwritePointer(DWORD address, DWORD value) {
  DWORD oldProtection;
  if (!VirtualProtect((void*)address, sizeof value, PAGE_EXECUTE_READWRITE,
                      &oldProtection))
    return false;

  *(DWORD*)address = value;
  VirtualProtect((void*)address, sizeof value, oldProtection, &oldProtection);
  FlushInstructionCache(GetCurrentProcess(), (void*)address, sizeof value);

  return true;
}
}
