#pragma once
#include "../BorrowedCode.logic.h"
#include "CallHook.h"

namespace SanAndreas10 {
const DWORD ReplayTextCounter = 0x45C223;
const CodeBytes OriginalReplayTextCounter = {0x40, 0x25, 0xFF,
                                             0xFF, 0x00, 0x00};

inline CodeBytes ReadReplayTextCounter() {
  CodeBytes bytes;
  memcpy(bytes.data(), (const void*)ReplayTextCounter, bytes.size());
  return bytes;
}

inline void WriteReplayTextCounter(const CodeBytes& bytes) {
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
