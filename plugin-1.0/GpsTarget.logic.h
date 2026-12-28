#pragma once

#include <math.h>

#include <vector>

enum class GpsMode { Off, MarkerOnly, AllTargets };

inline GpsMode NextMode(GpsMode mode) {
  switch (mode) {
    case GpsMode::Off:
      return GpsMode::MarkerOnly;
    case GpsMode::MarkerOnly:
      return GpsMode::AllTargets;
    default:
      return GpsMode::Off;
  }
}

struct Place {
  float x, y, z;
};

inline float FlatDistance(const Place& a, const Place& b) {
  return hypotf(a.x - b.x, a.y - b.y);
}

struct MapIcon {
  static const int NoPicture = 0;
  static const int PlayerMarker = 41;

  Place place;
  int picture;
  bool isShownOnlyNearby;
};

struct GpsTarget {
  bool exists, isPlayerMarker;
  Place place;
};

inline bool IsBetterTarget(const MapIcon& icon, const MapIcon& best,
                           const Place& player) {
  bool isObjective = icon.picture == MapIcon::NoPicture;
  bool isBestObjective = best.picture == MapIcon::NoPicture;
  if (isObjective != isBestObjective) return isObjective;

  return FlatDistance(icon.place, player) < FlatDistance(best.place, player);
}

inline GpsTarget ChooseTarget(const std::vector<MapIcon>& icons, GpsMode mode,
                              const Place& player) {
  if (mode == GpsMode::Off) return {};

  const MapIcon* best = nullptr;
  for (const MapIcon& icon : icons) {
    if (icon.picture == MapIcon::PlayerMarker) return {true, true, icon.place};
    if (mode == GpsMode::MarkerOnly || icon.isShownOnlyNearby) continue;
    if (!best || IsBetterTarget(icon, *best, player)) best = &icon;
  }

  if (!best) return {};
  return {true, false, best->place};
}
