#include <string.h>

#include "game/SaveFolder.h"

using namespace SanAndreas10;

const char OriginalSaveFolder[] = "\\GTA San Andreas User Files";
const char SeparateSaveFolder[] = "\\GTA San Andreas 1.0 User Files";

static bool UsesOriginalSaveFolder() {
  return strcmp(SaveFolderName(), OriginalSaveFolder) == 0;
}

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
  if (reason == DLL_PROCESS_ATTACH && IsRunning() && UsesOriginalSaveFolder())
    SetSaveFolderName(SeparateSaveFolder);

  return TRUE;
}
