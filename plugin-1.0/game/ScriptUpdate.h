#pragma once
#include "CallHook.h"

namespace SanAndreas10 {
typedef void(__cdecl* UpdateScripts)();
const DWORD ScriptUpdateCall = 0x53BFC7;

inline bool HookScriptUpdate(UpdateScripts replacement,
                             UpdateScripts& original) {
  if (!IsCall(ScriptUpdateCall)) return false;

  original = (UpdateScripts)CallTarget(ScriptUpdateCall);
  return RedirectCall(ScriptUpdateCall, replacement);
}
}
