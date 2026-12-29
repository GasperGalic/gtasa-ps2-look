#include <stdio.h>

#include <limits>
#include <random>
#include <vector>

#include "RouteStart.logic.h"

static const int PointCount = 40;
static const float NoRoute = std::numeric_limits<float>::infinity();

static RoadMap RandomMap(std::mt19937& random) {
  RoadMap map(PointCount);
  for (RoadPoint& point : map) {
    point.x = static_cast<float>(random() % 1000);
    point.y = static_cast<float>(random() % 1000);
  }

  for (int i = 0; i < PointCount * 3 / 2; i++) {
    int a = random() % PointCount, b = random() % PointCount;
    map[a].roads.push_back({b, false});
    map[b].roads.push_back({a, random() % 3 == 0});
  }

  return map;
}

static float ShortestDistance(const RoadMap& map, int start, int goal,
                              bool isWrongWayAllowed) {
  std::vector<float> distances(map.size(), NoRoute);
  distances[start] = 0;

  for (size_t round = 0; round < map.size(); round++)
    for (size_t point = 0; point < map.size(); point++)
      for (const Road& road : map[point].roads) {
        float length = DistanceBetween(map[point], map[road.end]);
        float distance = distances[point] + length;
        bool isAllowed = isWrongWayAllowed || !road.isWrongWay;
        if (isAllowed && distance < distances[road.end])
          distances[road.end] = distance;
      }

  return distances[goal];
}

static bool HasRoad(const RoadMap& map, int from, int to, bool isWrongWay) {
  for (const Road& road : map[from].roads)
    if (road.end == to && road.isWrongWay == isWrongWay) return true;

  return false;
}

static const char* RouteProblem(const RoadMap& map, int start, int goal) {
  std::vector<int> route = RouteSearch(map, {{start, 0}}, goal).Run();
  bool canReach = ShortestDistance(map, start, goal, true) < NoRoute;
  float shortestLegal = ShortestDistance(map, start, goal, false);

  if (route.empty()) return canReach ? "is missing" : nullptr;
  if (route.front() != start) return "did not start at the vehicle";
  if (route.back() != goal) return "did not lead the full way to the target";

  float distance = 0;
  for (size_t i = 1; i < route.size(); i++) {
    bool isLegal = HasRoad(map, route[i - 1], route[i], false);
    if (!isLegal && !HasRoad(map, route[i - 1], route[i], true))
      return "left the road";
    if (!isLegal && shortestLegal < NoRoute)
      return "went the wrong way, but a legal route exists";
    distance += DistanceBetween(map[route[i - 1]], map[route[i]]);
  }

  bool isTooLong = distance > shortestLegal + 0.1f;
  return isTooLong ? "was not the shortest" : nullptr;
}

static bool Passes(const std::vector<Place>& route,
                   const std::vector<FlatPoint>& expected) {
  if (route.size() != expected.size()) return false;

  for (size_t i = 0; i < route.size(); i++)
    if (route[i].x != expected[i].x || route[i].y != expected[i].y)
      return false;

  return true;
}

static bool TestBridgeStart() {
  const float bridge = 20;
  RoadMap map = {
      {0, 0, {{1, false}}, bridge},
      {100, 0, {{0, false}, {4, false}}, bridge},
      {50, 8, {{3, false}}, 0},
      {50, -90, {{2, false}, {4, false}}, 0},
      {200, 0, {{1, false}, {3, false}}, 0},
  };

  bool startsOnBridge =
      Passes(RouteFrom(map, {50, 0, bridge}, 4), {{50, 0}, {100, 0}, {200, 0}});
  bool startsBelow =
      Passes(RouteFrom(map, {50, 0, 0}, 4), {{50, 0}, {50, -90}, {200, 0}});

  if (startsOnBridge && startsBelow) return true;
  printf("The route did not start on the road of the vehicle.\n");
  return false;
}

static bool TestOneWayStart() {
  RoadMap map = {
      {0, 0, {{1, false}, {2, false}}},
      {100, 0, {{0, true}, {2, false}}},
      {0, 50, {{0, false}, {1, false}}},
  };

  std::vector<Place> route = RouteFrom(map, {10, 3, 0}, 2);
  if (Passes(route, {{10, 0}, {100, 0}, {0, 50}})) return true;

  printf("The route turned back on a one-way road.\n");
  return false;
}

static bool TestJunctionStart() {
  RoadMap map = {
      {0, 0, {{1, false}}},
      {100, 0, {{0, false}, {2, false}, {3, false}}},
      {100, 100, {{1, true}, {3, false}}},
      {200, -10, {{1, false}, {2, false}}},
  };

  std::vector<Place> route = RouteFrom(map, {100, 3, 0}, 3);
  if (Passes(route, {{100, 3}, {100, 0}, {200, -10}})) return true;

  printf("The route made a detour at a junction.\n");
  return false;
}

static bool TestEachPlaceOnRoad() {
  std::mt19937 random(1);

  for (int i = 0; i < 10000; i++) {
    float length = 10 + static_cast<float>(random() % 1000) / 7;
    float side = static_cast<float>(random() % 1000) / 7;
    float share = static_cast<float>(1 + random() % 998) / 1000;

    RoadMap map = {{0, 0, {{1, false}}}, {length, side, {{0, false}}}};
    Place player = {length * share, side * share + 1, 0};

    for (int goal : {0, 1})
      if (RouteFrom(map, player, goal).size() != 2) {
        printf("The route went back before it went to the target.\n");
        return false;
      }
  }

  return true;
}

int main() {
  if (!TestBridgeStart() || !TestOneWayStart()) return 1;
  if (!TestJunctionStart() || !TestEachPlaceOnRoad()) return 1;

  const unsigned int maps = 2000;
  std::mt19937 random(1);

  for (unsigned int number = 0; number < maps; number++) {
    RoadMap map = RandomMap(random);
    int start = random() % PointCount, goal = random() % PointCount;

    const char* problem = RouteProblem(map, start, goal);
    if (problem) {
      printf("Map %u: the route %s.\n", number, problem);
      return 1;
    }
  }

  printf("Random road maps: %u\n", maps);
  return 0;
}
