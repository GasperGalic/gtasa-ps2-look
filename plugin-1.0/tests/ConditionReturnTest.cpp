#include <stdio.h>

#include "ConditionReturn.logic.h"

static bool Expect(bool isTrue, const char* promise) {
  if (!isTrue) printf("Not true: %s.\n", promise);
  return isTrue;
}

static bool HasAfterRestart(const Condition& start, const Condition& now,
                            int health, int armour) {
  ConditionToReturn returned = ConditionFor(start, now);
  return returned.health == health &&
         now.armour + returned.addedArmour == armour;
}

static bool HasMoneyAfterRestart(int start, int now, int expected) {
  int added = ConditionFor({100, 0, start}, {100, 0, now}).addedMoney;
  return now + added == expected;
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
      Expect(HasMoneyAfterRestart(500, 400, 500) &&
                 HasMoneyAfterRestart(50, -50, 50),
             "CJ gets the hospital cost back") &&
      Expect(HasMoneyAfterRestart(500, 900, 900),
             "a restart never takes money away");
  if (!isCorrect) return 1;

  printf("Condition return: all promises are true\n");
  return 0;
}
