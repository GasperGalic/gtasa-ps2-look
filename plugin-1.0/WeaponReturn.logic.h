#pragma once

#include <vector>

struct Weapon {
  int type;
  int ammo;
};

typedef std::vector<Weapon> WeaponSlots;

inline bool CanReturnWeapon(int type) {
  const int none = 0, detonator = 40;
  return type != none && type != detonator;
}

inline std::vector<Weapon> WeaponsToReturn(const WeaponSlots& atStart,
                                           const WeaponSlots& now) {
  const int none = 0;
  std::vector<Weapon> missing;

  for (size_t slot = 0; slot < atStart.size() && slot < now.size(); slot++) {
    const Weapon& before = atStart[slot];
    const Weapon& current = now[slot];
    if (!CanReturnWeapon(before.type)) continue;

    if (current.type == none) missing.push_back(before);

    int lostAmmo = before.ammo - current.ammo;
    if (current.type == before.type && lostAmmo > 0)
      missing.push_back({before.type, lostAmmo});
  }

  return missing;
}
