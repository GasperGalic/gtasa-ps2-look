#include <stdio.h>

#include "WeaponReturn.logic.h"

static const Weapon Knife = {4, 1}, Pistol = {22, 100}, Silenced = {23, 40};
static const Weapon Carbine = {31, 300}, Kalashnikov = {30, 120};
static const int KnifeSlot = 1, PistolSlot = 2, RifleSlot = 5,
                 DetonatorSlot = 12;

static bool Expect(bool isTrue, const char* promise) {
  if (!isTrue) printf("Not true: %s.\n", promise);
  return isTrue;
}

static const WeaponSlots Nothing(13);

static WeaponSlots With(int slot, const Weapon& weapon,
                        WeaponSlots set = Nothing) {
  set[slot] = weapon;
  return set;
}

static bool TestLostWeapons() {
  WeaponSlots start = With(PistolSlot, Pistol, With(KnifeSlot, Knife));
  std::vector<Weapon> returned = WeaponsToReturn(start, Nothing);

  return Expect(returned.size() == 2 && returned[0].type == Knife.type &&
                    returned[1].type == Pistol.type &&
                    returned[1].ammo == Pistol.ammo,
                "CJ gets the weapons back that he lost");
}

static bool TestAmmo() {
  WeaponSlots start = With(PistolSlot, Pistol);
  WeaponSlots used = With(PistolSlot, {Pistol.type, 30});
  WeaponSlots more = With(PistolSlot, {Pistol.type, 500});

  std::vector<Weapon> returned = WeaponsToReturn(start, used);

  return Expect(returned.size() == 1 && returned[0].ammo == 70,
                "CJ has the same ammo as at the first start") &&
         Expect(WeaponsToReturn(start, more).empty() &&
                    WeaponsToReturn(start, start).empty(),
                "a restart never gives extra ammo");
}

static bool TestOtherWeapons() {
  WeaponSlots start = With(PistolSlot, Pistol);
  WeaponSlots detonator = With(DetonatorSlot, {40, 1});

  std::vector<Weapon> pistol =
      WeaponsToReturn(start, With(PistolSlot, Silenced));
  std::vector<Weapon> carbine =
      WeaponsToReturn(With(RifleSlot, Carbine), With(RifleSlot, Kalashnikov));

  return Expect(pistol.size() == 1 && pistol[0].type == Pistol.type &&
                    pistol[0].ammo == Pistol.ammo,
                "the weapon from the start replaces a new weapon") &&
         Expect(carbine.size() == 1 && carbine[0].type == Carbine.type &&
                    carbine[0].ammo == Carbine.ammo - Kalashnikov.ammo,
                "ammo that the game moves to the old rifle counts") &&
         Expect(WeaponsToReturn(Nothing, start).empty(),
                "CJ gets no weapon that he did not have at the start") &&
         Expect(WeaponsToReturn(detonator, Nothing).empty(),
                "a detonator without a bomb does not come back");
}

int main() {
  if (!TestLostWeapons() || !TestAmmo() || !TestOtherWeapons()) return 1;

  printf("Weapon return: all promises are true\n");
  return 0;
}
