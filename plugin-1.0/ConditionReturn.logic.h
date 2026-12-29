#pragma once

#include <algorithm>

struct Condition {
  int health;
  int armour;
  int money;
};

inline int LostSince(int before, int now) {
  return before > now ? before - now : 0;
}

struct ConditionToReturn {
  int health;
  int addedArmour;
  int addedMoney;
};

inline ConditionToReturn ConditionFor(const Condition& atStart,
                                      const Condition& now, int charge) {
  return {now.health + LostSince(atStart.health, now.health),
          LostSince(atStart.armour, now.armour),
          std::min(charge, LostSince(atStart.money, now.money))};
}
