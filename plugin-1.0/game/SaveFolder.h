#pragma once
#include <string.h>

#include "CallHook.h"

namespace SanAndreas10 {
const DWORD MakeSaveFolderFunction = 0x744FB0;
const DWORD SaveFolderNameCopy = 0x745039;
const DWORD SaveFolderNameParts = 0x74503A;
const DWORD SaveFolderNameReference = 0x74503F;
const BYTE OriginalNameCopy[] = {0xB9, 0x07, 0x00, 0x00, 0x00};

inline const char* SaveFolderName() {
  return (const char*)At<DWORD>(SaveFolderNameReference);
}

inline bool SetSaveFolderName(const char* name) {
  return OverwritePointer(SaveFolderNameReference, (DWORD)name);
}

inline bool CopiesOriginalLength() {
  return memcmp((void*)SaveFolderNameCopy, OriginalNameCopy,
                sizeof OriginalNameCopy) == 0;
}

inline bool SetCopiedNameParts(DWORD parts) {
  return OverwritePointer(SaveFolderNameParts, parts);
}

inline bool IsSaveFolderFunctionReplaced() {
  return At<BYTE>(MakeSaveFolderFunction) == JumpOpcode;
}
}
