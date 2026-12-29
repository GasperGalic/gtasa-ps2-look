#pragma once

#include <math.h>

#include <algorithm>
#include <functional>
#include <limits>
#include <queue>
#include <utility>
#include <vector>

struct Road {
  int end;
  bool isWrongWay;
};

struct RoadPoint {
  float x, y;
  std::vector<Road> roads;
  float z = 0;
};

using RoadMap = std::vector<RoadPoint>;

inline float DistanceBetween(const RoadPoint& a, const RoadPoint& b) {
  return hypotf(a.x - b.x, a.y - b.y);
}

inline float TravelCost(float length, bool isWrongWay) {
  const float wrongWayCost = 1000;
  return isWrongWay ? length * wrongWayCost : length;
}

struct StartPoint {
  int point;
  float distance;
};

class RouteSearch {
 public:
  RouteSearch(const RoadMap& roadMap, const std::vector<StartPoint>& points,
              int goalPoint)
      : map(roadMap),
        starts(points),
        goal(goalPoint),
        distances(roadMap.size(), std::numeric_limits<float>::infinity()),
        previous(roadMap.size(), -1),
        isFinished(roadMap.size(), false) {}

  std::vector<int> Run() {
    for (const StartPoint& start : starts)
      if (start.distance < distances[start.point])
        Reach(start.point, -1, start.distance);

    while (!waiting.empty()) {
      int point = waiting.top().second;
      waiting.pop();

      if (point == goal) return RouteToGoal();
      if (!isFinished[point]) FollowRoads(point);
    }

    return {};
  }

 private:
  using Candidate = std::pair<float, int>;

  const RoadMap& map;
  std::vector<StartPoint> starts;
  int goal;
  std::vector<float> distances;
  std::vector<int> previous;
  std::vector<bool> isFinished;
  std::priority_queue<Candidate, std::vector<Candidate>, std::greater<>>
      waiting;

  void Reach(int point, int from, float distance) {
    distances[point] = distance;
    previous[point] = from;

    float shortestRest = DistanceBetween(map[point], map[goal]);
    waiting.push({distance + shortestRest, point});
  }

  void FollowRoads(int point) {
    isFinished[point] = true;

    for (const Road& road : map[point].roads) {
      if (isFinished[road.end]) continue;

      float length = DistanceBetween(map[point], map[road.end]);
      float distance = distances[point] + TravelCost(length, road.isWrongWay);
      if (distance < distances[road.end]) Reach(road.end, point, distance);
    }
  }

  std::vector<int> RouteToGoal() const {
    std::vector<int> route;
    for (int point = goal; point != -1; point = previous[point])
      route.push_back(point);

    std::reverse(route.begin(), route.end());
    return route;
  }
};
