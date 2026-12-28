#pragma once
#include "Memory.h"

namespace SanAndreas10 {
const BYTE CallOpcode = 0xE8;
const DWORD CallLength = 5;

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
}
