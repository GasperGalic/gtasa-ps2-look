#pragma once
#include "CallHook.h"

namespace SanAndreas10 {
typedef int(__cdecl* BuildingCheck)(DWORD part);

const DWORD BuildingCheckFunction = 0x5D7F40;
const DWORD BuildingCheckCalls[] = {0x4C43CD, 0x4C48D9, 0x4C4F36};

inline bool AreBuildingChecksOriginal() {
  for (DWORD call : BuildingCheckCalls) {
    if (!CallsFunction(call, BuildingCheckFunction)) return false;
  }

  return true;
}

inline DWORD PipelineOwner(DWORD part) {
  const DWORD pipeline = At<DWORD>(part + 0x6C);
  return pipeline ? At<DWORD>(pipeline + 0x2C) : 0;
}

inline DWORD ShapeOf(DWORD part) { return At<DWORD>(part + 0x18); }

inline bool HasDayColours(DWORD shape) { return At<DWORD>(shape + 0x30) != 0; }

inline bool HasNightColours(DWORD shape) {
  const DWORD nightColours = At<DWORD>(0x8D12BC);
  return At<DWORD>(shape + nightColours) != 0;
}
}
