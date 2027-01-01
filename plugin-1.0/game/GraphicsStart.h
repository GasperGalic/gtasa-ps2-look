#pragma once
#include "CallHook.h"

namespace SanAndreas10 {
typedef int(__cdecl* StartGraphics)();
const DWORD GraphicsStartCall = 0x619D2E;

inline bool HookGraphicsStart(StartGraphics replacement,
                              StartGraphics& original) {
  if (!IsCall(GraphicsStartCall)) return false;

  original = (StartGraphics)CallTarget(GraphicsStartCall);
  return RedirectCall(GraphicsStartCall, replacement);
}
}
