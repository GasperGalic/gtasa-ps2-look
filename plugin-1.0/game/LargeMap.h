#pragma once
#include <string.h>

#include "Minimap.h"

namespace SanAndreas10 {
typedef void(__cdecl* DrawMapIcons)();
const DWORD OriginalMapIcons = 0x588050;
const DWORD LargeMapCodeStart = 0x575130, LargeMapCodeEnd = 0x576320;

inline bool HookLargeMapIcons(DrawMapIcons replacement) {
  bool isHooked = false;

  for (DWORD call = LargeMapCodeStart; call < LargeMapCodeEnd; call++) {
    if (CallsFunction(call, OriginalMapIcons))
      isHooked |= RedirectCall(call, replacement);
  }

  return isHooked;
}

inline void DrawOriginalMapIcons() { ((DrawMapIcons)OriginalMapIcons)(); }

inline ScreenPoint ScreenSize() {
  return {(float)At<int>(0xC17044), (float)At<int>(0xC17048)};
}

inline ScreenPoint LargeMapToScreen(float x, float y) {
  ScreenPoint inMap = MinimapPoint(x, y);
  ScreenPoint inMenu = MinimapToScreen(inMap.x, inMap.y);
  float horizontalUnit = ScreenSize().x * At<float>(0x859520);

  return {inMenu.x * horizontalUnit, inMenu.y * ScreenUnit()};
}

class NumberStyle {
 public:
  NumberStyle() {
    const float width = 0.3f, height = 0.75f, opaque = 255.0f;
    const int subtitleFont = 1, centred = 0, outline = 1;

    memcpy(saved, (const void*)TextStyle, sizeof saved);

    ((SetTwoFloats)0x719380)(width * ScreenUnit(), height * ScreenUnit());
    ((SetFloat)0x719420)(0.0f);
    ((SetFloat)0x719500)(opaque);
    ((SetNumber)0x719490)(subtitleFont);
    ((SetNumber)0x7195B0)(1);
    ((SetNumber)0x719610)(centred);
    ((SetTwoNumbers)0x7195C0)(0, 0);
    ((SetNumber)0x719590)(outline);
    ((SetNumber)0x719510)(Packed({0, 0, 0}));
  }

  ~NumberStyle() {
    ((void(__cdecl*)())0x71A210)();
    memcpy((void*)TextStyle, saved, sizeof saved);
  }

  void Print(const ScreenPoint& centre, const char* number,
             const Colour& colour) {
    typedef void(__cdecl * PrintLine)(float x, float y, const char* text);
    const float halfLine = 7.0f;

    ((SetNumber)0x719430)(Packed(colour));
    ((PrintLine)0x71A700)(centre.x, centre.y - halfLine * ScreenUnit(), number);
  }

 private:
  typedef void(__cdecl* SetNumber)(DWORD value);
  typedef void(__cdecl* SetTwoNumbers)(DWORD first, DWORD second);
  typedef void(__cdecl* SetFloat)(float value);
  typedef void(__cdecl* SetTwoFloats)(float first, float second);

  static const DWORD TextStyle = 0xC71A60;
  BYTE saved[0x40];

  static DWORD Packed(const Colour& colour) {
    return 255u << 24 | colour.blue << 16 | colour.green << 8 | colour.red;
  }
};
}
