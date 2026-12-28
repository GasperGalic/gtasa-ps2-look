#pragma once
#include "CallHook.h"

namespace SanAndreas10 {
const int FirstStoryMission = 11;
const int LastStoryMission = 112;
const DWORD MissionLoadCall = 0x489955;
const DWORD SuspendTimer = 0x5619D0;

inline int RequestedMission() { return At<int>(0xA43C78); }

inline bool IsStoryMission(int mission) {
  return mission >= FirstStoryMission && mission <= LastStoryMission;
}

inline bool IsMissionFailedShown() {
  const DWORD messages = 0xC1A970, styleSize = 0xC0;
  const int styles = 7;

  typedef const char*(__thiscall * FindText)(void* texts, const char* name);
  const char* failed = ((FindText)0x6A0050)((void*)0xC1B340, "M_FAIL");

  for (int style = 0; style < styles; style++) {
    if (At<const char*>(messages + style * styleSize) == failed) return true;
  }

  return false;
}

typedef void(__cdecl* MissionLoad)();

inline bool HookMissionLoad(MissionLoad replacement) {
  return CallsFunction(MissionLoadCall, SuspendTimer) &&
         RedirectCall(MissionLoadCall, replacement);
}

inline void ContinueMissionLoad() { ((MissionLoad)SuspendTimer)(); }
}
