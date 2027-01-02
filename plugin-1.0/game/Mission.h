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

inline bool IsRaceOver() {
  const DWORD missionVariables = 0xA48960, raceState = 49;
  const int showsResult = 14;
  return At<int>(missionVariables + raceState * sizeof(int)) >= showsResult;
}

inline bool HasDeathWithoutText(int mission) {
  const int race = 35, supplyLines = 73;
  return mission == supplyLines || (mission == race && !IsRaceOver());
}

inline const char* FindText(const char* name) {
  typedef const char*(__thiscall * Find)(void* texts, const char* name);
  return ((Find)0x6A0050)((void*)0xC1B340, name);
}

inline bool IsLargeTextShown(const char* name) {
  const DWORD messages = 0xC1A970, styleSize = 0xC0;
  const int styles = 7;
  const char* text = FindText(name);

  for (int style = 0; style < styles; style++) {
    if (At<const char*>(messages + style * styleSize) == text) return true;
  }

  return false;
}

inline bool IsMissionFailedShown() { return IsLargeTextShown("M_FAIL"); }

inline bool IsMissionPassedShown() { return IsLargeTextShown("M_PASS"); }

typedef void(__cdecl* MissionLoad)();

inline bool HookMissionLoad(MissionLoad replacement) {
  return CallsFunction(MissionLoadCall, SuspendTimer) &&
         RedirectCall(MissionLoadCall, replacement);
}

inline void ContinueMissionLoad() { ((MissionLoad)SuspendTimer)(); }
}
