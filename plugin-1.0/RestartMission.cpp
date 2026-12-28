#include "KeyPress.h"
#include "RestartOffer.logic.h"
#include "WeaponReturn.logic.h"
#include "game/Mission.h"
#include "game/Script.h"
#include "game/ScriptUpdate.h"
#include "game/State.h"
#include "game/Text.h"
#include "game/Weapons.h"

using namespace SanAndreas10;

static UpdateScripts originalUpdateScripts;
static KeyPress restartKey(VK_F6);
static RestartOffer offer;
static int startedMission;
static Position missionStart;
static WeaponSlots weaponsAtStart;

static WeaponSlots CurrentWeapons() {
  WeaponSlots slots;
  for (const HeldWeapon& held : PlayerWeapons())
    slots.push_back({held.type, held.ammo});

  return slots;
}

static void RestartWithWeapons() {
  std::vector<HeldWeapon> returned;
  for (const Weapon& weapon : WeaponsToReturn(weaponsAtStart, CurrentWeapons()))
    returned.push_back({weapon.type, weapon.ammo});

  StartMissionAt(startedMission, missionStart, returned);
}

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
    weaponsAtStart = CurrentWeapons();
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
      RestartWithWeapons();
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
