#pragma once

#include <math.h>

#include <algorithm>
#include <limits>
#include <vector>

#include "GpsTarget.logic.h"
#include "RoadHeight.logic.h"

struct FlatPoint {
  float x, y;
};

using FlatLine = std::vector<FlatPoint>;

struct Piece {
  FlatPoint start, end;
};

inline FlatPoint PointBetween(const FlatPoint& a, const FlatPoint& b,
                              float share) {
  return {a.x + (b.x - a.x) * share, a.y + (b.y - a.y) * share};
}

inline Place NearestOnRoad(const Place& start, const Place& end,
                           const Place& player) {
  float x = end.x - start.x, y = end.y - start.y;
  float squaredLength = x * x + y * y;
  if (squaredLength == 0) return start;

  float share =
      ((player.x - start.x) * x + (player.y - start.y) * y) / squaredLength;
  share = std::min(1.0f, std::max(0.0f, share));

  return {start.x + x * share, start.y + y * share,
          start.z + (end.z - start.z) * share};
}

inline size_t PieceAtHeight(const Place& player,
                            const std::vector<Place>& route) {
  float shortest = std::numeric_limits<float>::infinity();
  size_t best = 0;

  for (size_t end = 1; end < route.size(); end++) {
    Place nearest = NearestOnRoad(route[end - 1], route[end], player);
    float distance =
        DistanceWithHeight(FlatDistance(nearest, player), nearest.z - player.z);
    if (distance >= shortest) continue;

    shortest = distance;
    best = end;
  }

  return best;
}

inline size_t PieceBelow(const Place& player, const std::vector<Place>& route,
                         size_t end) {
  auto distance = [&](size_t i) {
    return FlatDistance(NearestOnRoad(route[i - 1], route[i], player), player);
  };

  while (end + 1 < route.size() && distance(end + 1) < distance(end)) end++;
  while (end > 1 && distance(end - 1) < distance(end)) end--;
  return end;
}

inline FlatLine LineFrom(const Place& player, const std::vector<Place>& route) {
  if (route.size() < 2) return {};

  size_t next = PieceBelow(player, route, PieceAtHeight(player, route));
  Place start = NearestOnRoad(route[next - 1], route[next], player);

  FlatLine line = {{start.x, start.y}};
  for (size_t i = next; i < route.size(); i++)
    line.push_back({route[i].x, route[i].y});
  return line;
}

inline bool CutAtCircle(Piece& piece, float radius) {
  float x = piece.end.x - piece.start.x, y = piece.end.y - piece.start.y;
  float a = x * x + y * y;
  float b = piece.start.x * x + piece.start.y * y;
  float c = piece.start.x * piece.start.x + piece.start.y * piece.start.y -
            radius * radius;

  float root = b * b - a * c;
  if (a == 0 || root <= 0) return false;

  float first = std::max(0.0f, (-b - sqrtf(root)) / a);
  float last = std::min(1.0f, (-b + sqrtf(root)) / a);
  if (first >= last) return false;

  piece = {PointBetween(piece.start, piece.end, first),
           PointBetween(piece.start, piece.end, last)};
  return true;
}

inline std::vector<Piece> PiecesOf(const FlatLine& line) {
  std::vector<Piece> pieces;
  for (size_t i = 1; i < line.size(); i++)
    pieces.push_back({line[i - 1], line[i]});

  return pieces;
}

inline std::vector<Piece> PiecesInCircle(const FlatLine& line, float radius) {
  std::vector<Piece> pieces;

  for (Piece piece : PiecesOf(line))
    if (CutAtCircle(piece, radius)) pieces.push_back(piece);

  return pieces;
}

inline void AddThickPiece(FlatLine& triangles, const Piece& piece,
                          float width) {
  float x = piece.end.x - piece.start.x, y = piece.end.y - piece.start.y;
  float length = hypotf(x, y);
  if (length == 0) return;

  x *= width / 2 / length;
  y *= width / 2 / length;
  FlatPoint corners[] = {
      {piece.start.x - x - y, piece.start.y - y + x},
      {piece.start.x - x + y, piece.start.y - y - x},
      {piece.end.x + x - y, piece.end.y + y + x},
      {piece.end.x + x + y, piece.end.y + y - x},
  };

  for (int corner : {0, 1, 2, 2, 1, 3}) triangles.push_back(corners[corner]);
}
