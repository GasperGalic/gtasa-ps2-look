#include <math.h>
#include <stdio.h>

#include <random>
#include <vector>

#include "GpsLine.logic.h"
#include "GpsTarget.logic.h"

static const Place Player = {0, 0, 0};
static const MapIcon Marker = {{900, 0, 0}, MapIcon::PlayerMarker, false};
static const MapIcon NearObjective = {{100, 0, 0}, MapIcon::NoPicture, false};
static const MapIcon FarObjective = {{500, 0, 0}, MapIcon::NoPicture, false};
static const MapIcon Contact = {{50, 0, 0}, 15, false};
static const MapIcon Shop = {{10, 0, 0}, 10, true};

static bool Expect(bool isTrue, const char* promise) {
  if (!isTrue) printf("Not true: %s.\n", promise);
  return isTrue;
}

static bool LeadsTo(const std::vector<MapIcon>& icons, GpsMode mode,
                    const MapIcon& expected) {
  GpsTarget target = ChooseTarget(icons, mode, Player);
  return target.exists && target.place.x == expected.place.x;
}

static bool TestModes() {
  GpsMode mode = GpsMode::Off;
  bool isOff = !ChooseTarget({Marker, NearObjective}, mode, Player).exists;

  mode = NextMode(mode);
  bool isMarkerOnly = LeadsTo({NearObjective, Marker}, mode, Marker) &&
                      !ChooseTarget({NearObjective}, mode, Player).exists;

  mode = NextMode(mode);
  bool isAll = LeadsTo({NearObjective, Marker}, mode, Marker) &&
               LeadsTo({NearObjective}, mode, NearObjective);

  return Expect(isOff, "there is no route when the GPS is off") &&
         Expect(isMarkerOnly, "the second mode uses only the marker") &&
         Expect(isAll, "the third mode uses the marker before a mission") &&
         Expect(NextMode(mode) == GpsMode::Off, "the key returns to off");
}

static bool TestMissionTargets() {
  const GpsMode all = GpsMode::AllTargets;
  std::vector<MapIcon> icons = {Shop, Contact, FarObjective, NearObjective};
  bool isShopIgnored = !ChooseTarget({Shop}, all, Player).exists;

  return Expect(LeadsTo(icons, all, NearObjective),
                "the nearest objective comes before a contact") &&
         Expect(LeadsTo({Shop, Contact}, all, Contact),
                "a contact is a target if there is no objective") &&
         Expect(isShopIgnored, "a shop is not a target");
}

static bool TestLineStart() {
  FlatLine route = {{0, 0}, {10, 0}, {10, 10}};
  FlatLine line = LineFrom({6, -1}, route);

  bool startsAtPlayer = line.size() == 3 && line[0].x == 6 && line[0].y == 0;
  bool keepsRest = startsAtPlayer && line[1].x == 10 && line[2].y == 10;

  FlatLine afterTurn = LineFrom({11, 5}, route);
  bool isTurnHidden = afterTurn.size() == 2 && afterTurn[0].x == 10 &&
                      afterTurn[0].y == 5 && afterTurn[1].y == 10;

  return Expect(keepsRest, "the line starts at the vehicle") &&
         Expect(isTurnHidden, "the road behind the vehicle is not shown") &&
         Expect(LineFrom({0, 0}, {}).empty(), "no route gives no line");
}

static bool TestLineStaysInMinimap() {
  std::mt19937 random(1);
  auto anywhere = [&] {
    return static_cast<float>(random() % 4001) / 1000 - 2;
  };

  for (int i = 0; i < 100000; i++) {
    FlatPoint start = {anywhere(), anywhere()}, end = {anywhere(), anywhere()};
    std::vector<Piece> pieces = PiecesInCircle({start, end}, 1);

    for (const Piece& piece : pieces)
      if (hypotf(piece.start.x, piece.start.y) > 1.001f ||
          hypotf(piece.end.x, piece.end.y) > 1.001f)
        return Expect(false, "the line stays in the minimap");

    bool isInside = hypotf(start.x, start.y) < 1 && hypotf(end.x, end.y) < 1;
    bool isSame = !pieces.empty() && fabsf(pieces[0].start.x - start.x) < 1e-5f;
    bool hasLength = start.x != end.x || start.y != end.y;
    if (isInside && hasLength && !isSame)
      return Expect(false, "the full line in the minimap is shown");
  }
  return true;
}

int main() {
  if (!TestModes() || !TestMissionTargets()) return 1;
  if (!TestLineStart() || !TestLineStaysInMinimap()) return 1;
  printf("GPS: all promises are true\n");
  return 0;
}
