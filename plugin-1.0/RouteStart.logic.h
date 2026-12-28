#pragma once

#include <limits>
#include <vector>

#include "GpsLine.logic.h"
#include "RoadHeight.logic.h"
#include "RouteSearch.logic.h"

struct RouteStart {
  Place place;
  std::vector<StartPoint> ends;
};

inline Place PlaceOf(const RoadPoint& point) {
  return {point.x, point.y, point.z};
}

inline StartPoint DriveTo(int point, const Place& from, const Place& end,
                          bool isWrongWay) {
  return {point, TravelCost(FlatDistance(from, end), isWrongWay)};
}

inline RouteStart StartOnNearestRoad(const RoadMap& map, const Place& player) {
  float shortest = std::numeric_limits<float>::infinity();
  RouteStart best = {};

  for (size_t i = 0; i < map.size(); i++)
    for (const Road& road : map[i].roads) {
      Place start = PlaceOf(map[i]), end = PlaceOf(map[road.end]);
      Place nearest = NearestOnRoad(start, end, player);

      float distance = DistanceWithHeight(FlatDistance(nearest, player),
                                          nearest.z - player.z);
      if (distance > shortest) continue;

      if (distance < shortest) best = {nearest, {}};
      shortest = distance;
      best.ends.push_back(DriveTo(road.end, nearest, end, road.isWrongWay));
    }

  return best;
}

inline std::vector<Place> RouteFrom(const RoadMap& map, const Place& player,
                                    int goal) {
  RouteStart start = StartOnNearestRoad(map, player);
  std::vector<int> points = RouteSearch(map, start.ends, goal).Run();
  if (points.empty()) return {};

  std::vector<Place> route = {start.place};
  for (int point : points) route.push_back(PlaceOf(map[point]));
  return route;
}
