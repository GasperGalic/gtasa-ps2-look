#pragma once

#include <math.h>

#include <algorithm>
#include <limits>
#include <vector>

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

inline FlatPoint NearestOnPiece(const Piece& piece, const FlatPoint& point) {
  float x = piece.end.x - piece.start.x, y = piece.end.y - piece.start.y;
  float squaredLength = x * x + y * y;
  if (squaredLength == 0) return piece.start;

  float share =
      ((point.x - piece.start.x) * x + (point.y - piece.start.y) * y) /
      squaredLength;
  return PointBetween(piece.start, piece.end,
                      std::min(1.0f, std::max(0.0f, share)));
}

inline FlatLine LineFrom(const FlatPoint& player, const FlatLine& route) {
  float shortest = std::numeric_limits<float>::infinity();
  FlatPoint start = {};
  size_t next = route.size();

  for (size_t i = 1; i < route.size(); i++) {
    FlatPoint nearest = NearestOnPiece({route[i - 1], route[i]}, player);
    float distance = hypotf(nearest.x - player.x, nearest.y - player.y);
    if (distance >= shortest) continue;

    shortest = distance;
    start = nearest;
    next = i;
  }

  FlatLine rest(route.begin() + next, route.end());
  if (!rest.empty()) rest.insert(rest.begin(), start);
  return rest;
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

inline std::vector<Piece> PiecesInCircle(const FlatLine& line, float radius) {
  std::vector<Piece> pieces;

  for (size_t i = 1; i < line.size(); i++) {
    Piece piece = {line[i - 1], line[i]};
    if (CutAtCircle(piece, radius)) pieces.push_back(piece);
  }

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
