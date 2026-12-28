#pragma once
#include <vector>

#include "CallHook.h"
#include "State.h"

namespace SanAndreas10 {
struct ScreenPoint {
  float x, y;
};
struct Colour {
  BYTE red, green, blue;
};

const DWORD MapIcons = 0xBA86F0, MapIconSize = 0x28;
const int MapIconCount = 175;
const DWORD MinimapCall = 0x58A38A;

struct MapIconData {
  Position position;
  int picture;
  bool isShownOnlyNearby;
};

inline Position PositionOf(DWORD entity) {
  DWORD matrix = At<DWORD>(entity + 0x14);
  DWORD place = matrix ? matrix + 0x30 : entity + 4;
  return {At<float>(place), At<float>(place + 4), At<float>(place + 8)};
}

inline DWORD EntityInPool(DWORD poolAddress, DWORD entitySize, DWORD handle) {
  DWORD pool = At<DWORD>(poolAddress);
  DWORD index = handle >> 8;
  if (!pool || index >= At<DWORD>(pool + 8)) return 0;

  bool isCurrent = At<BYTE>(At<DWORD>(pool + 4) + index) == (handle & 0xFF);
  return isCurrent ? At<DWORD>(pool) + index * entitySize : 0;
}

inline DWORD EntityOfIcon(int kind, DWORD handle) {
  enum { Vehicle = 1, Person = 2, Object = 3 };
  switch (kind) {
    case Vehicle:
      return EntityInPool(0xB74494, 0xA18, handle);
    case Person:
      return EntityInPool(0xB74490, 0x7C4, handle);
    case Object:
      return EntityInPool(0xB7449C, 0x19C, handle);
  }
  return 0;
}

inline bool ReadMapIcon(int number, MapIconData& icon) {
  DWORD address = MapIcons + number * MapIconSize;
  BYTE flags = At<BYTE>(address + 0x25), kinds = At<BYTE>(address + 0x26);
  bool isUsed = (flags & 2) != 0, isOnMap = (kinds & 2) != 0;
  if (!isUsed || !isOnMap) return false;

  int kind = kinds >> 2 & 15;
  bool isEntity = kind >= 1 && kind <= 3;
  DWORD entity = EntityOfIcon(kind, At<DWORD>(address + 4));
  if (isEntity && !entity) return false;

  Position fixed = {At<float>(address + 8), At<float>(address + 0xC),
                    At<float>(address + 0x10)};
  icon.position = isEntity ? PositionOf(entity) : fixed;
  icon.picture = At<BYTE>(address + 0x24);
  icon.isShownOnlyNearby = (flags & 4) != 0;
  return true;
}

inline ScreenPoint MinimapPoint(float x, float y) {
  typedef void(__cdecl * Transform)(ScreenPoint * result,
                                    const ScreenPoint* point);
  ScreenPoint world = {x, y}, result;

  ((Transform)0x583530)(&result, &world);

  return result;
}

inline ScreenPoint MinimapToScreen(float x, float y) {
  typedef void(__cdecl * Transform)(ScreenPoint * result,
                                    const ScreenPoint* point);
  ScreenPoint onMap = {x, y}, result;

  ((Transform)0x583480)(&result, &onMap);

  return result;
}

inline float ScreenUnit() { return At<int>(0xC17048) / 448.0f; }

class DrawingState {
 public:
  DrawingState() {
    const DWORD plain[Count][2] = {{Texture, 0},     {DepthTest, 0},
                                   {DepthWrite, 0},  {SourceBlend, 5},
                                   {TargetBlend, 6}, {Transparency, 1}};
    for (int i = 0; i < Count; i++) {
      states[i] = plain[i][0];
      Get(states[i], &values[i]);
      Set(states[i], plain[i][1]);
    }
  }

  ~DrawingState() {
    for (int i = 0; i < Count; i++) Set(states[i], values[i]);
  }

 private:
  enum {
    Texture = 1,
    DepthTest = 6,
    DepthWrite = 8,
    SourceBlend = 10,
    TargetBlend = 11,
    Transparency = 12
  };
  static const int Count = 6;
  DWORD states[Count], values[Count];

  static void Set(DWORD state, DWORD value) {
    typedef int(__cdecl * SetState)(DWORD state, DWORD value);
    ((SetState)At<DWORD>(At<DWORD>(0xC97B24) + 0x20))(state, value);
  }

  static void Get(DWORD state, DWORD* value) {
    typedef int(__cdecl * GetState)(DWORD state, DWORD * value);
    ((GetState)At<DWORD>(At<DWORD>(0xC97B24) + 0x24))(state, value);
  }
};

inline void DrawTriangles(const std::vector<ScreenPoint>& points,
                          const Colour& colour) {
  struct Vertex {
    float x, y, z, inverseDepth;
    DWORD colour;
    float u, v;
  };
  const int triangleList = 3;

  if (points.empty()) return;

  float z = At<float>(0xC80460), inverseDepth = At<float>(0xC80464);
  DWORD packed =
      255u << 24 | colour.red << 16 | colour.green << 8 | colour.blue;

  std::vector<Vertex> vertices;
  for (const ScreenPoint& point : points)
    vertices.push_back({point.x, point.y, z, inverseDepth, packed, 0, 0});

  typedef int(__cdecl * Draw)(int kind, Vertex* vertices, int count);
  ((Draw)0x734E90)(triangleList, vertices.data(), (int)vertices.size());
}

typedef void(__cdecl* DrawMinimap)();

inline bool HookMinimap(DrawMinimap replacement, DrawMinimap& original) {
  if (!IsCall(MinimapCall)) return false;

  original = (DrawMinimap)CallTarget(MinimapCall);
  return RedirectCall(MinimapCall, replacement);
}
}
