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
  const float junctionSize = 5;
  float distance = FlatDistance(from, end);
  bool isAtJunction = distance < junctionSize;

  return {point, TravelCost(distance, isWrongWay && !isAtJunction)};
}

inline bool IsWrongWay(const RoadMap& map, int from, int to) {
  for (const Road& road : map[from].roads)
    if (road.end == to) return road.isWrongWay;

  return true;
}

inline RouteStart StartOnRoad(const RoadMap& map, int first, int second,
                              const Place& place) {
  return {place,
          {DriveTo(first, place, PlaceOf(map[first]),
                   IsWrongWay(map, second, first)),
           DriveTo(second, place, PlaceOf(map[second]),
                   IsWrongWay(map, first, second))}};
}

inline RouteStart StartOnNearestRoad(const RoadMap& map, const Place& player) {
  float shortest = std::numeric_limits<float>::infinity();
  Place start = {};
  int first = -1, second = -1;

  for (size_t i = 0; i < map.size(); i++)
    for (const Road& road : map[i].roads) {
      Place nearest =
          NearestOnRoad(PlaceOf(map[i]), PlaceOf(map[road.end]), player);

      float distance = DistanceWithHeight(FlatDistance(nearest, player),
                                          nearest.z - player.z);
      if (distance >= shortest) continue;

      shortest = distance;
      start = nearest;
      first = static_cast<int>(i);
      second = road.end;
    }

  if (first == -1) return {};
  return StartOnRoad(map, first, second, start);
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
