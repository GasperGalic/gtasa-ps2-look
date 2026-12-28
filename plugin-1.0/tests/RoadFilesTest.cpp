#include <stdio.h>
#include <string.h>

#include <vector>

#include "RoadFiles.logic.h"

using Bytes = RoadFiles::Bytes;

struct TestLink {
  int area, number, lane;
};

struct TestPoint {
  float x, y;
  bool isForBoats;
  std::vector<TestLink> links;
  float height = 0;
};

struct TestLane {
  int targetArea, targetNumber, lanesToTarget, lanesAway;
};

template <typename Value>
static void Write(Bytes& file, Value value) {
  unsigned char bytes[sizeof(Value)];
  memcpy(bytes, &value, sizeof(Value));

  file.insert(file.end(), bytes, bytes + sizeof(Value));
}

static void WriteShort(Bytes& file, float value) {
  Write(file, static_cast<short>(value));
}

static Bytes RoadFile(int area, const std::vector<TestPoint>& points,
                      const std::vector<TestLane>& lanes) {
  std::vector<TestLink> links;
  for (const TestPoint& point : points)
    links.insert(links.end(), point.links.begin(), point.links.end());

  Bytes file;
  for (size_t count :
       {points.size(), points.size(), size_t{0}, lanes.size(), links.size()})
    Write(file, static_cast<unsigned int>(count));

  size_t firstLink = 0;
  for (size_t i = 0; i < points.size(); i++) {
    const TestPoint& point = points[i];
    Write(file, 0LL);
    for (float value : {point.x * 8, point.y * 8, point.height * 8, 0.0f})
      WriteShort(file, value);
    for (size_t value : {firstLink, static_cast<size_t>(area), i, size_t{0}})
      Write(file, static_cast<unsigned short>(value));

    size_t boats = point.isForBoats ? 128 : 0;
    Write(file, static_cast<unsigned int>(point.links.size() | boats));
    firstLink += point.links.size();
  }

  for (const TestLane& lane : lanes) {
    Write(file, 0);
    Write(file, static_cast<unsigned short>(lane.targetArea));
    Write(file, static_cast<unsigned short>(lane.targetNumber));
    Write(file, static_cast<short>(0));
    Write(file, (lane.lanesToTarget | lane.lanesAway << 3) << 8);
  }

  for (const TestLink& link : links) {
    Write(file, static_cast<unsigned short>(link.area));
    Write(file, static_cast<unsigned short>(link.number));
  }

  file.insert(file.end(), 768, 0);

  for (const TestLink& link : links)
    Write(file, static_cast<unsigned short>(link.lane));

  return file;
}

static Bytes FirstArea() {
  std::vector<TestPoint> points = {
      {-100.5f, 20, false, {{0, 1, 0}}},
      {0, 20, false, {{0, 0, 0}, {7, 0, 1}, {0, 2, 1}}},
      {50, 50, true, {{0, 1, 0}}},
      {900, 900, false, {}},
  };
  return RoadFile(0, points, {{0, 1, 1, 0}, {7, 0, 1, 1}});
}

static Bytes SecondArea() {
  return RoadFile(7, {{100, 20, false, {{0, 1, 1}}, 12.5f}}, {});
}

static bool Expect(bool isTrue, const char* promise) {
  if (!isTrue) printf("Not true: %s.\n", promise);
  return isTrue;
}

static bool IsWrongWay(const RoadMap& map, float fromX, float toX) {
  for (const RoadPoint& point : map)
    for (const Road& road : point.roads)
      if (point.x == fromX && map[road.end].x == toX) return road.isWrongWay;

  printf("There is no road from %.1f to %.1f.\n", fromX, toX);
  return false;
}

static bool HasTwoWayRoad(const RoadMap& map, float firstX, float secondX) {
  int legalDirections = 0;
  for (const RoadPoint& point : map)
    for (const Road& road : point.roads) {
      float endX = map[road.end].x;
      bool joinsBoth = (point.x == firstX && endX == secondX) ||
                       (point.x == secondX && endX == firstX);
      if (joinsBoth && !road.isWrongWay) legalDirections++;
    }
  return legalDirections == 2;
}

static bool TestRoadMap() {
  RoadFiles files;
  bool areRead = files.Add(FirstArea()) && files.Add(SecondArea());
  if (!Expect(areRead, "the files are read")) return false;

  RoadMap map = files.Build();
  size_t roads = 0;
  for (const RoadPoint& point : map) roads += point.roads.size();

  bool hasMainRoads = Expect(map.size() == 3 && roads == 4,
                             "only connected roads for cars are on the map");
  bool keepsOneWay =
      Expect(!IsWrongWay(map, -100.5f, 0) && IsWrongWay(map, 0, -100.5f),
             "a one-way road has one legal direction");
  bool joinsAreas =
      Expect(HasTwoWayRoad(map, 0, 100), "a two-way road joins two files");
  return hasMainRoads && keepsOneWay && joinsAreas;
}

static bool TestRepeatedFile() {
  RoadFiles files;
  bool areRead = files.Add(FirstArea()) && files.Add(FirstArea()) &&
                 files.Add(SecondArea());
  if (!Expect(areRead, "a repeated file is read")) return false;

  RoadMap map = files.Build();
  bool isSameMap = map.size() == 3 && HasTwoWayRoad(map, 0, 100);
  return Expect(isSameMap, "a repeated file does not change the roads");
}

static bool TestRoadHeight() {
  RoadFiles files;
  files.Add(FirstArea());
  files.Add(SecondArea());
  RoadMap map = files.Build();

  int highPoint = NearestPoint(map, 100, 20, 12.5f, true);
  bool hasHeight = highPoint >= 0 && map[highPoint].z == 12.5f;
  return Expect(hasHeight, "a road point has the height of the road file");
}

static bool TestHighPlaces() {
  RoadMap map = {{0, 0, {}, 10}, {90, 0, {}, 30}, {0, 8, {}, 18}};

  bool isStreetBelow = NearestPoint(map, 0, 0, 80, true) == 0;
  bool isBridge = NearestPoint(map, 0, 2, 19, true) == 2;
  bool isRoadBelowBridge = NearestPoint(map, 0, 6, 11, true) == 0;

  return Expect(isStreetBelow, "a high target uses the street below it") &&
         Expect(isBridge && isRoadBelowBridge,
                "a bridge and the road below it are different");
}

static bool TestRoadToRemovedPoint() {
  RoadMap map = {
      {0, 0, {}},
      {10, 0, {{0, false}, {2, false}}},
      {20, 0, {{1, false}}},
  };

  RoadMap network = LargestNetwork(map);
  bool areRoadsValid = network.size() == 2;

  for (const RoadPoint& point : network)
    for (const Road& road : point.roads)
      if (road.end < 0 || road.end > 1) areRoadsValid = false;

  return Expect(areRoadsValid, "each road ends at a point on the map");
}

static bool TestDamagedFiles() {
  Bytes file = FirstArea();

  for (size_t size = 0; size < file.size(); size++) {
    Bytes cut(file.begin(), file.begin() + size);
    if (!Expect(!RoadFiles().Add(cut), "a cut file is refused")) return false;
  }

  Bytes tooManyLinks = file;
  tooManyLinks[sizeof(int) * 5 + 16] = 200;
  if (!Expect(!RoadFiles().Add(tooManyLinks), "a wrong link is refused"))
    return false;

  const unsigned int impossibleCount = 1u << 30;
  Bytes tooManyPoints(file.size(), 0);
  memcpy(tooManyPoints.data(), &impossibleCount, sizeof impossibleCount);
  return Expect(!RoadFiles().Add(tooManyPoints),
                "an impossible number of points is refused");
}

int main() {
  if (!TestRoadMap() || !TestRoadToRemovedPoint()) return 1;
  if (!TestRepeatedFile() || !TestRoadHeight()) return 1;
  if (!TestHighPlaces() || !TestDamagedFiles()) return 1;

  printf("Road files: all promises are true\n");
  return 0;
}
