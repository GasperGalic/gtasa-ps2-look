#include <stdio.h>

#include "SaveRules.logic.h"

static const int Facts = 10;

static SaveMoment MomentFrom(int bits) {
  bool facts[Facts];
  for (int i = 0; i < Facts; i++) facts[i] = (bits >> i & 1) != 0;

  return {facts[0], facts[1], facts[2], facts[3], facts[4],
          facts[5], facts[6], facts[7], facts[8], facts[9]};
}

static const char* BrokenPromise(const SaveMoment& now) {
  SaveAnswer answer = AnswerSaveKey(now);
  bool isInMission = now.isMissionFlagSet || now.isMissionScriptActive;
  bool isBusy = now.isMenuOpen || now.isCutscenePlaying;
  bool isFree =
      now.isAlive && !now.isArrested && !isBusy && !now.isControlTakenAway;
  bool isStandingOutdoors =
      now.isOnGround && !now.isInVehicle && !now.isIndoors;

  if (answer.canSave && isInMission) return "never save during a mission";
  if (answer.canSave && !isFree) return "never save when CJ is not free";
  if (answer.canSave && !isStandingOutdoors)
    return "save only on foot, on the ground and outdoors";
  if (!answer.canSave && isFree && !isInMission && isStandingOutdoors)
    return "always save when it is safe";
  if (!answer.canSave && isFree && !answer.message)
    return "tell the player why a save is not possible";
  if (answer.message && (isBusy || !now.isAlive || now.isArrested))
    return "show no message over a menu, a cutscene or an arrest";

  return nullptr;
}

int main() {
  const int moments = 1 << Facts;

  for (int bits = 0; bits < moments; bits++) {
    const char* promise = BrokenPromise(MomentFrom(bits));
    if (promise) {
      printf("Moment %d breaks the promise: %s.\n", bits, promise);
      return 1;
    }
  }

  printf("Save rules: all %d moments are correct\n", moments);
  return 0;
}
