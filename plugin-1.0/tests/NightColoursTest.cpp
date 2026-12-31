#include <stdio.h>

#include "NightColours.logic.h"

static const unsigned long NoPipeline = 0;
static const unsigned long Skin = 0x116;
static const unsigned long OtherOwner = 0x200;

static bool Expect(bool isTrue, const char* promise) {
  if (!isTrue) printf("Not true: %s.\n", promise);
  return isTrue;
}

static bool TestEffects() {
  return Expect(IsBuilding({false, MaterialEffects, true, true}),
                "a model with a material effect uses its night colours");
}

static bool TestOtherModels() {
  return Expect(
             !IsBuilding({false, Skin, true, true}),
             "the parachute and other models with a skin stay as they are") &&
         Expect(!IsBuilding({false, NoPipeline, true, true}) &&
                    !IsBuilding({false, OtherOwner, true, true}),
                "the game decides about all other models") &&
         Expect(!IsBuilding({false, MaterialEffects, true, false}) &&
                    !IsBuilding({false, MaterialEffects, false, true}),
                "an effect without both sets of colours stays as it is");
}

static bool TestGameDecision() {
  return Expect(IsBuilding({true, NoPipeline, true, true}) &&
                    IsBuilding({true, OtherOwner, false, false}),
                "a building of the game stays a building");
}

int main() {
  if (!TestEffects() || !TestOtherModels() || !TestGameDecision()) return 1;

  printf("Night colours: only models with a material effect change\n");
  return 0;
}
