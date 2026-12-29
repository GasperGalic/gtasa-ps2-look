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
  std::vector<Place> route = {{0, 0, 0}, {10, 0, 0}, {10, 10, 0}};
  FlatLine line = LineFrom({6, -1, 0}, route);

  bool startsAtPlayer = line.size() == 3 && line[0].x == 6 && line[0].y == 0;
  bool keepsRest = startsAtPlayer && line[1].x == 10 && line[2].y == 10;

  FlatLine afterTurn = LineFrom({11, 5, 0}, route);
  bool isTurnHidden = afterTurn.size() == 2 && afterTurn[0].x == 10 &&
                      afterTurn[0].y == 5 && afterTurn[1].y == 10;

  return Expect(keepsRest, "the line starts at the vehicle") &&
         Expect(isTurnHidden, "the road behind the vehicle is not shown") &&
         Expect(LineFrom({0, 0, 0}, {}).empty(), "no route gives no line");
}

static bool StartsAt(const Place& player, const std::vector<Place>& route,
                     const FlatPoint& start, size_t points) {
  FlatLine line = LineFrom(player, route);
  return line.size() == points && fabsf(line[0].x - start.x) < 0.01f &&
         fabsf(line[0].y - start.y) < 0.01f;
}

static bool TestLineKeepsLoop() {
  std::vector<Place> route = {
      {0, -10, 0}, {0, 20, 0}, {25, 20, 4}, {25, 0, 8}, {-300, 0, 8}};
  std::vector<Place> fromPointAhead(route.begin() + 1, route.end());

  for (float y = -9; y < 10; y++)
    if (!StartsAt({6, y, 1}, route, {0, y}, 5))
      return Expect(false, "the line keeps a loop over the road");

  return Expect(StartsAt({0, 4, 1}, fromPointAhead, {0, 20}, 4),
                "the line keeps a loop if the route starts ahead") &&
         Expect(StartsAt({6, 1, 9}, route, {6, 0}, 2),
                "a completed loop is not shown again");
}

static bool TestLineDuringJump() {
  std::vector<Place> down = {{0, 0, 30}, {25, 0, 20}, {100, 0, 0}};
  std::vector<Place> up = {{0, 0, 0}, {75, 0, 20}, {100, 0, 30}};

  for (float jump = 1; jump <= 15; jump++)
    for (float x = 26; x < 75; x++) {
      float heightDown = 20 - (x - 25) * 20 / 75 + jump;
      float heightUp = x * 20 / 75 + jump;

      if (!StartsAt({x, 0, heightDown}, down, {x, 0}, 2) ||
          !StartsAt({x, 0, heightUp}, up, {x, 0}, 3))
        return Expect(false, "the line stays below a vehicle that jumps");
    }
  return true;
}

static bool TestLineSkipsParallelRoad() {
  for (float gap : {8.0f, 15.0f, 40.0f})
    for (float lane : {-3.0f, 0.0f, 3.0f}) {
      std::vector<Place> turnBehind = {
          {100, gap, 0}, {-20, gap, 0}, {-20, 0, 0}, {200, 0, 0}};
      std::vector<Place> turnAhead = {
          {0, 0, 0}, {0, 200, 0}, {gap, 200, 0}, {gap, -500, 0}};

      if (!StartsAt({100, lane, 1}, turnBehind, {100, 0}, 2) ||
          !StartsAt({gap + lane, -5, 1}, turnAhead, {gap, -5}, 2))
        return Expect(false, "the line starts on the road of the vehicle");
    }
  return true;
}

static bool TestLargeMapHasFullLine() {
  std::vector<Place> route = {{0, 0, 0}, {900, 0, 0}, {900, 2500, 0}};
  std::vector<Piece> pieces = PiecesOf(LineFrom({0, 0, 0}, route));

  bool isComplete = pieces.size() == 2 && pieces[0].start.x == 0 &&
                    pieces[0].end.x == pieces[1].start.x &&
                    pieces[1].end.y == 2500;
  return Expect(isComplete, "the large map shows the full way to the target") &&
         Expect(PiecesOf({}).empty(),
                "the large map has no line without a route");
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
  if (!TestLineStart() || !TestLineKeepsLoop()) return 1;
  if (!TestLineSkipsParallelRoad() || !TestLineDuringJump()) return 1;
  if (!TestLineStaysInMinimap() || !TestLargeMapHasFullLine()) return 1;
  printf("GPS: all promises are true\n");
  return 0;
}
