#pragma once
#include <windows.h>

namespace SanAndreas10 {
inline bool IsTestedSkyGfx() {
  const DWORD testedTimestamp = 0x5EAAD55E, testedSize = 0xAD000;
  const BYTE* module = (const BYTE*)GetModuleHandleA("skygfx.asi");
  if (!module) return false;

  const IMAGE_DOS_HEADER* dos = (const IMAGE_DOS_HEADER*)module;
  const IMAGE_NT_HEADERS* nt =
      (const IMAGE_NT_HEADERS*)(module + dos->e_lfanew);

  return nt->FileHeader.TimeDateStamp == testedTimestamp &&
         nt->OptionalHeader.SizeOfImage == testedSize;
}
}
