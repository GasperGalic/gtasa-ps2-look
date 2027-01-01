#pragma once
#include <array>

#include "CallHook.h"

namespace SanAndreas10 {
typedef std::array<unsigned char, 6> ReplayTextBytes;
const DWORD ReplayTextCounter = 0x45C223;
const ReplayTextBytes OriginalReplayTextCounter = {0x40, 0x25, 0xFF,
                                                   0xFF, 0x00, 0x00};

inline ReplayTextBytes ReadReplayTextCounter() {
  ReplayTextBytes bytes;
  memcpy(bytes.data(), (const void*)ReplayTextCounter, bytes.size());
  return bytes;
}

inline void WriteReplayTextCounter(const ReplayTextBytes& bytes) {
  void* const code = (void*)ReplayTextCounter;
  DWORD oldProtection;
  if (!VirtualProtect(code, bytes.size(), PAGE_EXECUTE_READWRITE,
                      &oldProtection))
    return;

  memcpy(code, bytes.data(), bytes.size());
  VirtualProtect(code, bytes.size(), oldProtection, &oldProtection);
  FlushInstructionCache(GetCurrentProcess(), code, bytes.size());
}
}
