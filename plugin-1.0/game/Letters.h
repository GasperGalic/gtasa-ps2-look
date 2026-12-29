#pragma once
#include <d3d9.h>

#include "CallHook.h"

namespace SanAndreas10 {
struct Raster;
struct Texture;

const DWORD SignTextureFunction = 0x6FECA0;
const DWORD PlateTextureFunction = 0x6FDEA0;
const BYTE SignTextureStart[JumpLength] = {0x83, 0xEC, 0x0C, 0x56, 0x57};
const BYTE PlateTextureStart[JumpLength] = {0x53, 0x8A, 0x5C, 0x24, 0x0C};

const DWORD SignLetterCell = 0x6FE260;
const DWORD PlateLetterCell = 0x6FD7C0;

const int SmallerCopies = 0x8000;

struct LetterFormat {
  int raster;
  D3DFORMAT picture;
};
const LetterFormat WithOpacity = {0x504 | SmallerCopies, D3DFMT_A8R8G8B8};
const LetterFormat WithoutOpacity = {0x604 | SmallerCopies, D3DFMT_X8R8G8B8};

struct SheetInGame {
  DWORD texture, pixels;
};
const SheetInGame SignSheet = {0xC3EF84, 0xC3EF88};
const SheetInGame PlateSheet = {0xC3EF5C, 0xC3EF78};

inline Raster* SheetRaster(const SheetInGame& sheet) {
  DWORD texture = At<DWORD>(sheet.texture);
  return texture ? At<Raster*>(texture) : nullptr;
}

inline BYTE* SheetPixels(const SheetInGame& sheet) {
  return At<BYTE*>(sheet.pixels);
}

inline int RasterWidth(Raster* raster) { return At<int>((DWORD)raster + 0x0C); }
inline int RasterHeight(Raster* raster) {
  return At<int>((DWORD)raster + 0x10);
}
inline int RasterDepth(Raster* raster) { return At<int>((DWORD)raster + 0x14); }
inline int RasterBytesInRow(Raster* raster) {
  return At<int>((DWORD)raster + 0x18);
}

inline Raster* CreateRaster(int width, int height, int format) {
  typedef Raster*(__cdecl * Create)(int width, int height, int depth,
                                    int format);
  return ((Create)0x7FB230)(width, height, 32, format);
}

inline void DestroyRaster(Raster* raster) {
  ((void(__cdecl*)(Raster*))0x7FB020)(raster);
}

inline IDirect3DTexture9* volatile& PictureOf(Raster* raster) {
  return At<IDirect3DTexture9*>((DWORD)raster + At<DWORD>(0xB4E9E0));
}

inline int CountCopies(Raster* raster) {
  return (int)PictureOf(raster)->GetLevelCount();
}

inline bool LockCopy(Raster* raster, int copy, DWORD use,
                     D3DLOCKED_RECT* locked) {
  return SUCCEEDED(PictureOf(raster)->LockRect(copy, locked, nullptr, use));
}

inline void UnlockCopy(Raster* raster, int copy) {
  PictureOf(raster)->UnlockRect(copy);
}

inline bool LimitCopies(Raster* raster, D3DFORMAT format, int copies) {
  IDirect3DDevice9* device = At<IDirect3DDevice9*>(0xC97C28);

  IDirect3DTexture9* limited = nullptr;
  if (FAILED(device->CreateTexture(RasterWidth(raster), RasterHeight(raster),
                                   copies, 0, format, D3DPOOL_MANAGED, &limited,
                                   nullptr))) {
    return false;
  }

  PictureOf(raster)->Release();
  PictureOf(raster) = limited;
  return true;
}

inline Texture* CreateTexture(Raster* raster) {
  return ((Texture * (__cdecl*)(Raster*))0x7F37C0)(raster);
}

inline void SetTextureName(Texture* texture, const char* name) {
  ((void(__cdecl*)(Texture*, const char*))0x7F38A0)(texture, name);
}

inline void SmoothAtAllDistances(Texture* texture) {
  const BYTE linearBetweenLevels = 6;
  At<BYTE>((DWORD)texture + 0x50) = linearBetweenLevels;
}

inline void FindLetterCell(DWORD function, char letter, int* column, int* row) {
  __asm {
    push row
    push column
    mov al, letter
    call function
    add esp, 8
  }
}

__declspec(naked) inline Texture* __cdecl OriginalSignTexture(const char*,
                                                              int) {
  __asm {
    sub esp, 0x0C
    push esi
    push edi
    push 0x6FECA5
    ret
  }
}

__declspec(naked) inline Texture* __cdecl OriginalPlateTexture(const char*,
                                                               int) {
  __asm {
    push ebx
    mov bl, [esp + 0x0C]
    push 0x6FDEA5
    ret
  }
}
}
