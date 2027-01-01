#include "BorrowedCode.logic.h"
#include "game/GraphicsStart.h"
#include "game/ReplayText.h"
#include "game/ScriptUpdate.h"

using namespace SanAndreas10;

static StartGraphics originalStartGraphics;
static UpdateScripts originalUpdateScripts;
static BorrowedCode replayText(OriginalReplayTextCounter);

static int __cdecl RestoreCodeAndStartGraphics() {
  if (replayText.ShouldRestore(ReadReplayTextCounter()))
    WriteReplayTextCounter(replayText.Original());

  return originalStartGraphics();
}

static void __cdecl GiveBackCodeAndUpdateScripts() {
  if (replayText.ShouldGiveBack(ReadReplayTextCounter()))
    WriteReplayTextCounter(replayText.Changed());

  originalUpdateScripts();
}

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
  if (reason == DLL_PROCESS_ATTACH && IsRunning() &&
      HookScriptUpdate(&GiveBackCodeAndUpdateScripts, originalUpdateScripts))
    HookGraphicsStart(&RestoreCodeAndStartGraphics, originalStartGraphics);

  return TRUE;
}
