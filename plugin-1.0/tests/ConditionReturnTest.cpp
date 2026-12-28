#include <stdio.h>

#include "ConditionReturn.logic.h"
#include "MoneyCharge.logic.h"

static bool Expect(bool isTrue, const char* promise) {
  if (!isTrue) printf("Not true: %s.\n", promise);
  return isTrue;
}

static bool HasAfterRestart(const Condition& start, const Condition& now,
                            int health, int armour) {
  ConditionToReturn returned = ConditionFor(start, now, 0);
  return returned.health == health &&
         now.armour + returned.addedArmour == armour;
}

static bool HasMoneyAfterRestart(int start, int now, int charge, int expected) {
  int added = ConditionFor({100, 0, start}, {100, 0, now}, charge).addedMoney;
  return now + added == expected;
}

static int ChargeAfter(int moneyBefore, int moneySpent, int hospitalCost) {
  const bool free = true, inHospital = false;
  int money = moneyBefore;

  MoneyCharge charge;
  charge.MissionStarted(money);
  charge.Update(free, money);

  money -= moneySpent;
  charge.Update(free, money);
  charge.Update(inHospital, money);

  money -= hospitalCost;
  charge.Update(free, money);
  charge.Update(free, money);

  return charge.Total();
}

int main() {
  bool isCorrect =
      Expect(HasAfterRestart({100, 80, 0}, {40, 0, 0}, 100, 80),
             "CJ gets the health and the armour back that he lost") &&
      Expect(HasAfterRestart({100, 80, 0}, {100, 30, 0}, 100, 80),
             "worn armour gets only the lost part back") &&
      Expect(HasAfterRestart({100, 0, 0}, {40, 0, 0}, 100, 0),
             "CJ gets no armour if he had none at the start") &&
      Expect(HasAfterRestart({20, 10, 0}, {100, 50, 0}, 100, 50),
             "a restart never takes health or armour away") &&
      Expect(ChargeAfter(500, 0, 100) == 100 &&
                 HasMoneyAfterRestart(500, 400, 100, 500),
             "CJ gets the hospital cost back") &&
      Expect(ChargeAfter(5000, 3000, 100) == 100 &&
                 ChargeAfter(5000, 3000, 0) == 0 &&
                 HasMoneyAfterRestart(5000, 1900, 100, 2000),
             "CJ does not get the money back that he spent") &&
      Expect(HasMoneyAfterRestart(500, 900, 100, 900),
             "a restart never gives more money than before the mission");
  if (!isCorrect) return 1;

  printf("Condition return: all promises are true\n");
  return 0;
}
