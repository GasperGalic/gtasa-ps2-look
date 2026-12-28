#pragma once

#include <math.h>

#include <limits>
#include <vector>

#include "RoadHeight.logic.h"
#include "RouteSearch.logic.h"

inline std::vector<int> ConnectedPoints(const RoadMap& map, int start,
                                        std::vector<bool>& isVisited) {
  std::vector<int> found = {start};
  isVisited[start] = true;

  for (size_t i = 0; i < found.size(); i++)
    for (const Road& road : map[found[i]].roads) {
      if (isVisited[road.end]) continue;

      isVisited[road.end] = true;
      found.push_back(road.end);
    }

  return found;
}

inline RoadMap LargestNetwork(const RoadMap& map) {
  std::vector<bool> isVisited(map.size(), false);
  std::vector<int> largest;

  for (size_t start = 0; start < map.size(); start++) {
    if (isVisited[start]) continue;

    std::vector<int> network =
        ConnectedPoints(map, static_cast<int>(start), isVisited);

    if (network.size() > largest.size()) largest = network;
  }

  std::vector<int> newNumbers(map.size(), -1);
  for (size_t i = 0; i < largest.size(); i++)
    newNumbers[largest[i]] = static_cast<int>(i);

  RoadMap result;
  for (int point : largest) {
    result.push_back({map[point].x, map[point].y, {}, map[point].z});

    for (const Road& road : map[point].roads) {
      int end = newNumbers[road.end];
      if (end != -1) result.back().roads.push_back({end, road.isWrongWay});
    }
  }

  return result;
}

inline int NearestPoint(const RoadMap& map, float x, float y, float z,
                        bool isHeightKnown) {
  float shortest = std::numeric_limits<float>::infinity();
  int nearest = -1;

  for (size_t i = 0; i < map.size(); i++) {
    float height = isHeightKnown ? map[i].z - z : 0;
    float flat = hypotf(map[i].x - x, map[i].y - y);

    float distance = DistanceWithHeight(flat, height);
    if (distance >= shortest) continue;

    shortest = distance;
    nearest = static_cast<int>(i);
  }

  return nearest;
}
