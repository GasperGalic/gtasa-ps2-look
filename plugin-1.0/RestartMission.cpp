#include "KeyPress.h"
#include "RestartOffer.logic.h"
#include "game/Mission.h"
#include "game/Script.h"
#include "game/ScriptUpdate.h"
#include "game/State.h"
#include "game/Text.h"

using namespace SanAndreas10;

static UpdateScripts originalUpdateScripts;
static KeyPress restartKey(VK_F6);
static RestartOffer offer;
static int startedMission;
static Position missionStart;

static bool CanRestart() {
  return IsAlive() && !IsIndoors() && !IsMenuOpen() && !IsCutscenePlaying() &&
         !IsControlTakenAway() && !IsMissionScriptActive() &&
         !IsMissionFlagSet() && IsScreenVisible();
}

static void __cdecl RememberMissionStart() {
  bool canStartAgain = IsStoryMission(RequestedMission()) && IsAlive() &&
                       !IsIndoors() && IsScreenBlack();

  if (canStartAgain) {
    startedMission = RequestedMission();
    missionStart = PlayerPosition();
  }

  offer.MissionStarted(canStartAgain);
  ContinueMissionLoad();
}

static void __cdecl UpdateScriptsAndOfferRestart() {
  originalUpdateScripts();

  GameMoment now = {FrameNumber(), GameTime(),   IsMissionFailedShown(),
                    IsArrested(),  CanRestart(), restartKey.WasJustPressed()};

  switch (offer.Update(now)) {
    case RestartOffer::ShowMessage:
      ShowHelp("Press F6 to start the mission again.");
      break;
    case RestartOffer::Restart:
      StartMissionAt(startedMission, missionStart);
      break;
    default:
      break;
  }
}

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
  if (reason == DLL_PROCESS_ATTACH && IsRunning() &&
      HookMissionLoad(&RememberMissionStart))
    HookScriptUpdate(&UpdateScriptsAndOfferRestart, originalUpdateScripts);

  return TRUE;
}
