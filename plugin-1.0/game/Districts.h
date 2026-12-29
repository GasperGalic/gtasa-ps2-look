#pragma once
#include <string.h>

#include <string>
#include <vector>

#include "Memory.h"

namespace SanAndreas10 {
struct DistrictData {
  std::string name;
  short left, bottom, right, top;
};

inline std::vector<DistrictData> Districts() {
  const DWORD firstZone = 0xBA3798, zoneSize = 0x20, zoneCount = 0xBA3794;
  const int wholeState = 0, zoneLimit = 380;
  const BYTE namedOnScreen = 0;

  std::vector<DistrictData> districts;
  for (int i = wholeState + 1; i < At<short>(zoneCount) && i < zoneLimit; i++) {
    DWORD zone = firstZone + i * zoneSize;
    if (At<BYTE>(zone + 0x1E) != namedOnScreen) continue;

    const char* name = (const char*)(zone + 8);
    districts.push_back({std::string(name, strnlen(name, 8)),
                         At<short>(zone + 0x10), At<short>(zone + 0x12),
                         At<short>(zone + 0x16), At<short>(zone + 0x18)});
  }

  return districts;
}
}
