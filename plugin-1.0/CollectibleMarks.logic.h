#pragma once

#include <math.h>

enum class Collectible { None, GangTag, Snapshot, Horseshoe, Oyster };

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

inline bool IsOnMinimap(float x, float y) {
  const float mapRadius = 0.92f;
  return hypotf(x, y) <= mapRadius;
}

enum class HeightMark { Higher, Lower, SameHeight };

inline HeightMark HeightMarkFor(float height, float playerHeight) {
  const float higher = 2.0f, lower = -4.0f;
  float difference = height - playerHeight;

  if (difference > higher) return HeightMark::Higher;
  if (difference < lower) return HeightMark::Lower;

  return HeightMark::SameHeight;
}
