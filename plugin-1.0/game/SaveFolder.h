#pragma once
#include "Memory.h"

namespace SanAndreas10 {
const DWORD SaveFolderNameReference = 0x74503F;

inline const char* SaveFolderName() {
  return (const char*)At<DWORD>(SaveFolderNameReference);
}

inline bool SetSaveFolderName(const char* name) {
  return OverwritePointer(SaveFolderNameReference, (DWORD)name);
}
}
