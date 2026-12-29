#pragma once
#include "Memory.h"

namespace SanAndreas10 {
const BYTE CallOpcode = 0xE8;
const DWORD CallLength = 5;
const BYTE JumpOpcode = 0xE9;
const DWORD JumpLength = 5;

inline bool IsCall(DWORD call) { return At<BYTE>(call) == CallOpcode; }

inline DWORD CallTarget(DWORD call) {
  return call + CallLength + At<DWORD>(call + 1);
}

inline bool CallsFunction(DWORD call, DWORD function) {
  return IsCall(call) && CallTarget(call) == function;
}

template <typename Function>
bool RedirectCall(DWORD call, Function* replacement) {
  return IsCall(call) &&
         OverwritePointer(call + 1, (DWORD)replacement - (call + CallLength));
}

template <typename Function>
bool RedirectFunction(DWORD function, const BYTE (&start)[JumpLength],
                      Function* replacement) {
  if (memcmp((void*)function, start, JumpLength) != 0) return false;

  const DWORD distance = (DWORD)replacement - (function + JumpLength);
  const DWORD jumpAndDistance = distance << 8 | JumpOpcode;

  return OverwritePointer(function + 1, distance) &&
         OverwritePointer(function, jumpAndDistance);
}
}
