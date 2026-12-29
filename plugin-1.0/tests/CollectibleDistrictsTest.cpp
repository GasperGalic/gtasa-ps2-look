#include <stdio.h>

#include "CollectibleDistricts.logic.h"

const std::vector<DistrictArea> Areas = {
    {"County", 0, 0, 2000, 1000},  {"County", 2000, 0, 2100, 100},
    {"Grove", 100, 100, 200, 200}, {"Beach", 600, 100, 700, 200},
    {"Beach", 700, 100, 900, 300},
};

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
             "the map counts horseshoes, oysters and snapshots") &&
         Expect(CollectibleInPickup(medicine, once) == Collectible::None &&
                    CollectibleInPickup(camera, once) == Collectible::None,
                "the map does not count other pickups");
}

static bool TestTags() {
  return Expect(!IsTagFinished(0) && !IsTagFinished(228),
                "a tag stays in the count until the game counts it") &&
         Expect(IsTagFinished(229) && IsTagFinished(255),
                "a finished tag is not in the count");
}

static bool TestCounts() {
  auto counts = CountPerDistrict(Areas, {{Collectible::GangTag, 110, 110},
                                         {Collectible::GangTag, 190, 190},
                                         {Collectible::Oyster, 150, 120}});
  const int* remaining = counts[0].remaining;

  return Expect(counts.size() == 1 && counts[0].name == "Grove",
                "a collectible counts for the smallest district around it") &&
         Expect(remaining[(int)Collectible::GangTag] == 2 &&
                    remaining[(int)Collectible::Oyster] == 1,
                "each kind has its own number");
}

static bool TestPlaceOfNumber() {
  auto first = CountPerDistrict(Areas, {{Collectible::Oyster, 610, 110}});
  auto second = CountPerDistrict(Areas, {{Collectible::Oyster, 890, 290}});
  auto both = CountPerDistrict(Areas, {{Collectible::Oyster, 610, 110},
                                       {Collectible::Oyster, 890, 290}});

  return Expect(first[0].x == second[0].x && first[0].y == second[0].y,
                "the number does not show the place of the collectible") &&
         Expect(both.size() == 1 && both[0].x == 800 && both[0].y == 200,
                "a district with two areas has one number");
}

static bool TestOutsideDistricts() {
  auto atSea = CountPerDistrict(Areas, {{Collectible::Oyster, 950, -500}});
  auto inCounty = CountPerDistrict(Areas, {{Collectible::Oyster, 250, 250}});
  auto inSmallPart = CountPerDistrict(Areas, {{Collectible::Oyster, 2050, 50}});

  return Expect(atSea.size() == 1 && atSea[0].name == "Beach",
                "a collectible at sea counts for the nearest district") &&
         Expect(inCounty.size() == 1 && inCounty[0].name == "Grove" &&
                    inSmallPart.size() == 1 && inSmallPart[0].name == "Beach",
                "a city or a county never has a number of its own") &&
         Expect(CountPerDistrict({}, {{Collectible::Oyster, 0, 0}}).empty(),
                "the map shows no numbers without districts");
}

static bool TestScreenEdges() {
  const float half = 20, screen = 1000;

  return Expect(!IsOnScreen(-1, screen) && !IsOnScreen(1001, screen) &&
                    IsOnScreen(5, screen),
                "a district outside the screen has no number on the screen") &&
         Expect(KeptOnScreen(5, half, screen) == 20 &&
                    KeptOnScreen(995, half, screen) == 980,
                "a number at the edge of the screen is fully on the screen") &&
         Expect(KeptOnScreen(500, half, screen) == 500,
                "a number away from the edge stays at its place");
}

int main() {
  bool isCorrect = TestKinds() && TestTags() && TestCounts() &&
                   TestPlaceOfNumber() && TestOutsideDistricts() &&
                   TestScreenEdges();
  if (!isCorrect) return 1;

  printf("Collectible districts: all promises are true\n");
  return 0;
}
