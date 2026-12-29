#pragma once
#include <vector>

#include "State.h"

namespace SanAndreas10 {
struct HeldWeapon {
  int type;
  int ammo;
};

inline std::vector<HeldWeapon> PlayerWeapons() {
  const int slotCount = 13;
  const DWORD firstSlot = 0x5A0, slotSize = 0x1C, ammo = 0xC;

  std::vector<HeldWeapon> weapons;
  for (int i = 0; i < slotCount; i++) {
    DWORD slot = Player() + firstSlot + i * slotSize;
    weapons.push_back({At<int>(slot), At<int>(slot + ammo)});
  }

  return weapons;
}

inline int ModelOfWeapon(int weapon) {
  typedef DWORD(__cdecl * FindWeaponInfo)(int weapon, int skill);
  const int normalSkill = 1;
  const DWORD model = 0xC;

  DWORD info = ((FindWeaponInfo)0x743C60)(weapon, normalSkill);

  return At<int>(info + model);
}
}
