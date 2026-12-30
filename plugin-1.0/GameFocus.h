#pragma once
#include <windows.h>

inline bool IsGameFocused() {
  DWORD focusedProcess = 0;
  GetWindowThreadProcessId(GetForegroundWindow(), &focusedProcess);
  return focusedProcess == GetCurrentProcessId();
}
