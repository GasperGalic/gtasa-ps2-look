#include <string.h>

#include "KeyPress.h"
#include "SaveRules.logic.h"
#include "game/ScriptUpdate.h"
#include "game/State.h"
#include "game/Text.h"

using namespace SanAndreas10;

static UpdateScripts originalUpdateScripts;
static KeyPress saveKey(VK_F5);

static SaveMoment CurrentMoment() {
  SaveMoment now = {};
  now.isAlive = IsAlive();
  now.isArrested = IsArrested();
  now.isMenuOpen = IsMenuOpen();
  now.isCutscenePlaying = IsCutscenePlaying();
  now.isMissionFlagSet = IsMissionFlagSet();
  now.isMissionScriptActive = IsMissionScriptActive();
  now.isControlTakenAway = IsControlTakenAway();
  now.isInVehicle = IsInVehicle();
  now.isIndoors = IsIndoors();
  now.isOnGround = now.isAlive && IsOnGround();

  return now;
}

static void TryToSave() {
  SaveAnswer answer = AnswerSaveKey(CurrentMoment());

  if (answer.canSave) OpenSaveMenu();
  if (answer.message) ShowHelp(answer.message);
}

static void __cdecl UpdateScriptsAndQuickSave() {
  originalUpdateScripts();
  if (saveKey.WasJustPressed()) TryToSave();
}

static void LoadSaveKey(HINSTANCE plugin) {
  char settingsPath[MAX_PATH];
  GetModuleFileNameA(plugin, settingsPath, MAX_PATH);

  char* extension = strrchr(settingsPath, '.');
  if (!extension) return;
  strcpy(extension, ".ini");

  saveKey.ChangeKey(
      GetPrivateProfileIntA("QuickSave", "Key", VK_F5, settingsPath));
}

BOOL WINAPI DllMain(HINSTANCE plugin, DWORD reason, LPVOID) {
  if (reason == DLL_PROCESS_ATTACH && IsRunning()) {
    LoadSaveKey(plugin);
    HookScriptUpdate(&UpdateScriptsAndQuickSave, originalUpdateScripts);
  }

  return TRUE;
}
