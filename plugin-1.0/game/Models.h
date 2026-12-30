#pragma once
#include "CallHook.h"

namespace SanAndreas10 {
struct Entity;

const DWORD RenderEntityFunction = 0x534310;
const BYTE RenderEntityStart[JumpLength] = {0x51, 0x56, 0x8B, 0xF1, 0x8B};
const DWORD AfterRenderEntityStart = 0x534317;

typedef DWORD ModelName;

inline DWORD ModelOf(Entity* entity) {
  const int model = At<short>((DWORD)entity + 0x22);
  return model < 0 ? 0 : At<DWORD>(0xA9B0C8 + model * 4);
}

inline ModelName NameOfModel(DWORD model) { return At<DWORD>(model + 0x4); }
inline short TextureFileOfModel(DWORD model) { return At<short>(model + 0xA); }
inline BYTE OpacityOfModel(DWORD model) { return At<BYTE>(model + 0xC); }
inline WORD FlagsOfModel(DWORD model) { return At<WORD>(model + 0x12); }

inline ModelName FindModelName(const char* name) {
  typedef ModelName(__cdecl * UppercaseKey)(const char* name);
  return ((UppercaseKey)0x53CF30)(name);
}

inline int FindTextureFile(const char* name) {
  typedef int(__cdecl * FindTextureSlot)(const char* name);
  return ((FindTextureSlot)0x731850)(name);
}

__declspec(naked) inline void __fastcall OriginalRenderEntity(Entity*) {
  __asm {
    push ecx
    push esi
    mov esi, ecx
    mov eax, [esi + 0x18]
    push AfterRenderEntityStart
    ret
  }
}
}
