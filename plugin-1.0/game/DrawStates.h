#pragma once
#include <d3d9.h>

#include "CallHook.h"

namespace SanAndreas10 {
const DWORD FlushStatesFunction = 0x7FC200;
const BYTE FlushStatesStart[JumpLength] = {0xA1, 0xEC, 0xA5, 0xC9, 0x00};
const DWORD AfterFlushStatesStart = 0x7FC205;

inline IDirect3DDevice9* DrawingDevice() {
  return At<IDirect3DDevice9*>(0xC97C28);
}

inline DWORD DrawState(D3DRENDERSTATETYPE state) {
  return At<DWORD>(0xC991D0 + state * 8);
}

inline void SetDrawState(D3DRENDERSTATETYPE state, DWORD value) {
  typedef void(__cdecl * SetRenderState)(DWORD state, DWORD value);
  ((SetRenderState)0x7FC2D0)(state, value);
}

__declspec(naked) inline void __cdecl OriginalFlushStates() {
  __asm {
    mov eax, dword ptr ds:[0xC9A5EC]
    push AfterFlushStatesStart
    ret
  }
}
}
