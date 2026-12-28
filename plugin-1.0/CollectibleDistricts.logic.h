#pragma once

#include <math.h>

#include <algorithm>
#include <string>
#include <vector>

enum class Collectible { GangTag, Snapshot, Horseshoe, Oyster, None };
const int CollectibleKinds = (int)Collectible::None;

inline Collectible CollectibleInPickup(int model, int type) {
  const int oysterModel = 953, horseshoeModel = 954;
  const int snapshotType = 20;

  if (type == snapshotType) return Collectible::Snapshot;
  if (model == horseshoeModel) return Collectible::Horseshoe;
  if (model == oysterModel) return Collectible::Oyster;

  return Collectible::None;
}

inline bool IsTagFinished(int paint) {
  const int unfinishedPaint = 228;
  return paint > unfinishedPaint;
}

struct DistrictArea {
  std::string name;
  float left, bottom, right, top;

  float Size() const { return (right - left) * (top - bottom); }

  float DistanceTo(float x, float y) const {
    float beside = std::max({left - x, x - right, 0.0f});
    float above = std::max({bottom - y, y - top, 0.0f});

    return hypotf(beside, above);
  }
};

struct CollectiblePlace {
  Collectible kind;
  float x, y;
};

struct DistrictCount {
  std::string name;
  float x, y;
  int remaining[CollectibleKinds];
};

const float SquareKilometre = 1000.0f * 1000.0f;

inline bool IsCityOrCounty(const std::vector<DistrictArea>& areas,
                           const std::string& name) {
  return std::any_of(
      areas.begin(), areas.end(), [&name](const DistrictArea& area) {
        return area.name == name && area.Size() > SquareKilometre;
      });
}

inline std::vector<DistrictArea> WithoutCitiesAndCounties(
    const std::vector<DistrictArea>& areas) {
  std::vector<DistrictArea> districts;
  for (const DistrictArea& area : areas) {
    if (!IsCityOrCounty(areas, area.name)) districts.push_back(area);
  }

  return districts;
}

inline const DistrictArea& DistrictOf(const std::vector<DistrictArea>& areas,
                                      const CollectiblePlace& place) {
  auto isBetter = [&place](const DistrictArea& a, const DistrictArea& b) {
    float distanceA = a.DistanceTo(place.x, place.y);
    float distanceB = b.DistanceTo(place.x, place.y);

    if (distanceA != distanceB) return distanceA < distanceB;
    return a.Size() < b.Size();
  };

  return *std::min_element(areas.begin(), areas.end(), isBetter);
}

inline DistrictCount EmptyCount(const std::vector<DistrictArea>& areas,
                                const std::string& name) {
  const DistrictArea* largest = nullptr;
  for (const DistrictArea& area : areas) {
    if (area.name != name) continue;
    if (!largest || area.Size() > largest->Size()) largest = &area;
  }

  float x = (largest->left + largest->right) / 2;
  float y = (largest->bottom + largest->top) / 2;

  return {name, x, y, {}};
}

inline std::vector<DistrictCount> CountPerDistrict(
    const std::vector<DistrictArea>& allAreas,
    const std::vector<CollectiblePlace>& places) {
  std::vector<DistrictArea> areas = WithoutCitiesAndCounties(allAreas);
  std::vector<DistrictCount> counts;
  if (areas.empty()) return counts;

  for (const CollectiblePlace& place : places) {
    const std::string& name = DistrictOf(areas, place).name;
    auto count = std::find_if(
        counts.begin(), counts.end(),
        [&name](const DistrictCount& known) { return known.name == name; });

    if (count == counts.end())
      count = counts.insert(count, EmptyCount(areas, name));
    count->remaining[(int)place.kind]++;
  }

  return counts;
}

inline bool IsOnScreen(float centre, float screenSize) {
  return centre >= 0 && centre <= screenSize;
}

inline float KeptOnScreen(float centre, float halfSize, float screenSize) {
  float last = std::max(halfSize, screenSize - halfSize);
  return std::min(std::max(centre, halfSize), last);
}
