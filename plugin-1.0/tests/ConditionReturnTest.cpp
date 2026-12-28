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

int main() {
  bool isCorrect =
      Expect(HasAfterRestart({100, 80}, {40, 0}, 100, 80),
             "CJ gets the health and the armour back that he lost") &&
      Expect(HasAfterRestart({100, 80}, {100, 30}, 100, 80),
             "worn armour gets only the lost part back") &&
      Expect(HasAfterRestart({100, 0}, {40, 0}, 100, 0),
             "CJ gets no armour if he had none at the start") &&
      Expect(HasAfterRestart({20, 10}, {100, 50}, 100, 50),
             "a restart never takes health or armour away");
  if (!isCorrect) return 1;

  printf("Condition return: all promises are true\n");
  return 0;
}
