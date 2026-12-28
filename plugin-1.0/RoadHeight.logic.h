#pragma once

#include <math.h>

#include <algorithm>

inline float DistanceWithHeight(float flatDistance, float heightDifference) {
  const float heightWeight = 3, largestHeightEffect = 25;
  float height = fabsf(heightDifference) * heightWeight;
  return hypotf(flatDistance, std::min(height, largestHeightEffect));
}
