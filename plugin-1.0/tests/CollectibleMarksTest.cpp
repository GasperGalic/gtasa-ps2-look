#include <stdio.h>

#include "CollectibleMarks.logic.h"

static bool Expect(bool isTrue, const char* promise) {
  if (!isTrue) printf("Not true: %s.\n", promise);
  return isTrue;
}

static bool TestKinds() {
  const int once = 3, snapshot = 20, camera = 1253, medicine = 1240;

  return Expect(
             CollectibleInPickup(954, once) == Collectible::Horseshoe &&
                 CollectibleInPickup(953, once) == Collectible::Oyster &&
                 CollectibleInPickup(camera, snapshot) == Collectible::Snapshot,
             "horseshoes, oysters and snapshots show on the minimap") &&
         Expect(CollectibleInPickup(medicine, once) == Collectible::None &&
                    CollectibleInPickup(camera, once) == Collectible::None,
                "other pickups do not show on the minimap");
}

static bool TestTags() {
  return Expect(!IsTagFinished(0) && !IsTagFinished(228),
                "a tag shows until the game counts it") &&
         Expect(IsTagFinished(229) && IsTagFinished(255),
                "a finished tag does not show");
}

static bool TestDistance() {
  return Expect(IsOnMinimap(0, 0) && IsOnMinimap(0.6f, -0.6f),
                "a near collectible shows") &&
         Expect(!IsOnMinimap(0.9f, 0.9f) && !IsOnMinimap(-5, 0),
                "no icon is outside the circle of the minimap");
}

static bool TestHeight() {
  const float player = 10;

  return Expect(HeightMarkFor(40, player) == HeightMark::Higher,
                "a collectible on a roof points up") &&
         Expect(HeightMarkFor(-20, player) == HeightMark::Lower,
                "an oyster below CJ points down") &&
         Expect(HeightMarkFor(9, player) == HeightMark::SameHeight &&
                    HeightMarkFor(11, player) == HeightMark::SameHeight,
                "a collectible at the height of CJ is a square");
}

int main() {
  bool isCorrect = TestKinds() && TestTags() && TestDistance() && TestHeight();
  if (!isCorrect) return 1;

  printf("Collectible marks: all promises are true\n");
  return 0;
}
