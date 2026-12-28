#pragma once
#include "CallHook.h"

namespace SanAndreas10 {
typedef void(__cdecl* PrintText)(float x, float y, const char* start,
                                 const char* end, float spaceWidth);

const PrintText Print = (PrintText)0x719B40;
const DWORD TopRightCopyCall = 0x719DA5;
const DWORD BottomLeftCopyCall = 0x719E5C;

inline BYTE TextOpacity() { return At<BYTE>(0xC71A63); }
inline void SetTextOpacity(BYTE opacity) { At<BYTE>(0xC71A63) = opacity; }

inline bool CallsPrint(DWORD call) { return CallsFunction(call, (DWORD)Print); }

inline void ShowHelp(const char* text) {
  typedef void(__cdecl * ShowHelpMessage)(const char* text, bool quick,
                                          bool permanent, bool addToBrief);
  ((ShowHelpMessage)0x588BE0)(text, true, false, false);
}
}
