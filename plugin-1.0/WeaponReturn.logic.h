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

inline bool KeepsAmmoOfReplacedWeapon(size_t slot) {
  const size_t shotguns = 3, rifles = 5;
  return slot >= shotguns && slot <= rifles;
}

inline std::vector<Weapon> WeaponsToReturn(const WeaponSlots& atStart,
                                           const WeaponSlots& now) {
  std::vector<Weapon> missing;

  for (size_t slot = 0; slot < atStart.size() && slot < now.size(); slot++) {
    const Weapon& before = atStart[slot];
    const Weapon& current = now[slot];
    if (!CanReturnWeapon(before.type)) continue;

    bool isSameWeapon = current.type == before.type;
    bool isAmmoKept = isSameWeapon || KeepsAmmoOfReplacedWeapon(slot);

    int ammo = before.ammo - (isAmmoKept ? current.ammo : 0);
    if (ammo < 0) ammo = 0;

    if (!isSameWeapon || ammo > 0) missing.push_back({before.type, ammo});
  }

  return missing;
}
