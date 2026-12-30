#include <string.h>

#include "SaveFolderChange.logic.h"
#include "game/SaveFolder.h"

using namespace SanAndreas10;

static bool UsesOriginalSaveFolder() {
  return strcmp(SaveFolderName(), OriginalSaveFolder) == 0;
}

static bool UseSeparateSaveFolder() {
  switch (ChooseSaveFolderChange(CopiesOriginalLength(),
                                 IsSaveFolderFunctionReplaced())) {
    case SaveFolderChange::LengthAndName:
      return SetCopiedNameParts(SeparateNameParts) &&
             SetSaveFolderName(SeparateSaveFolder);
    case SaveFolderChange::NameOnly:
      return SetSaveFolderName(SeparateSaveFolder);
    case SaveFolderChange::NotSupported:
      return false;
  }

  return false;
}

static void TellNotSupported() {
  MessageBoxA(nullptr,
              "SeparateSaves does not support this version of the game. "
              "The game uses the saves of the launcher version.",
              "SeparateSaves", MB_OK | MB_ICONWARNING | MB_SETFOREGROUND);
}

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
  if (reason == DLL_PROCESS_ATTACH && IsRunning() && UsesOriginalSaveFolder() &&
      !UseSeparateSaveFolder())
    TellNotSupported();

  return TRUE;
}
