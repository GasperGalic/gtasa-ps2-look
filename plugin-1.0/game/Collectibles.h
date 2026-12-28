#pragma once
#include <vector>

#include "Minimap.h"

namespace SanAndreas10 {
struct PickupData {
  Position position;
  int model;
  int type;
  bool isWaiting;
};

struct GangTagData {
  Position position;
  int paint;
};

inline std::vector<PickupData> Pickups() {
  const DWORD firstPickup = 0x9788C0, pickupSize = 0x20;
  const int pickupCount = 620;
  const float unitsPerMetre = 8.0f;

  std::vector<PickupData> pickups;
  for (int i = 0; i < pickupCount; i++) {
    DWORD pickup = firstPickup + i * pickupSize;
    int type = At<BYTE>(pickup + 0x1C);
    if (!type) continue;

    Position position = {At<short>(pickup + 0x10) / unitsPerMetre,
                         At<short>(pickup + 0x12) / unitsPerMetre,
                         At<short>(pickup + 0x14) / unitsPerMetre};
    bool isWaiting = (At<BYTE>(pickup + 0x1D) & 1) != 0;

    pickups.push_back({position, At<short>(pickup + 0x18), type, isWaiting});
  }

  return pickups;
}

inline std::vector<GangTagData> GangTags() {
  const DWORD firstTag = 0xA9A8C0, tagSize = 8, tagCount = 0xA9AD70;
  const int tagLimit = 150;

  std::vector<GangTagData> tags;
  for (int i = 0; i < At<int>(tagCount) && i < tagLimit; i++) {
    DWORD tag = firstTag + i * tagSize;
    DWORD entity = At<DWORD>(tag);
    if (entity) tags.push_back({PositionOf(entity), At<BYTE>(tag + 4)});
  }

  return tags;
}
}
