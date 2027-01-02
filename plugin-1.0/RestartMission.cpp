#include <math.h>

#include "ConditionReturn.logic.h"
#include "KeyPress.h"
#include "MoneyCharge.logic.h"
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
static bool wasScreenBlack;
static Position missionStart;
static WeaponSlots weaponsAtStart;
static Condition conditionAtStart;
static MoneyCharge charge;

static WeaponSlots CurrentWeapons() {
  WeaponSlots slots;
  for (const HeldWeapon& held : PlayerWeapons())
    slots.push_back({held.type, held.ammo});

  return slots;
}

static Condition CurrentCondition() {
  return {(int)ceilf(PlayerHealth()), (int)ceilf(PlayerArmour()),
          PlayerMoney()};
}

static void RestartAsBefore() {
  std::vector<HeldWeapon> returned;
  for (const Weapon& weapon : WeaponsToReturn(weaponsAtStart, CurrentWeapons()))
    returned.push_back({weapon.type, weapon.ammo});

  ConditionToReturn condition =
      ConditionFor(conditionAtStart, CurrentCondition(), charge.Total());

  StartMissionAgain({startedMission, wasScreenBlack, missionStart, returned,
                     condition.health, condition.addedArmour,
                     condition.addedMoney});
}

static bool CanRestart() {
  return IsAlive() && !IsIndoors() && !IsMenuOpen() && !IsCutscenePlaying() &&
         !IsControlTakenAway() && !IsMissionScriptActive() &&
         !IsMissionFlagSet() && IsScreenVisible();
}

static void __cdecl RememberMissionStart() {
  bool isStartKnown = IsScreenBlack() || !IsInVehicle();
  bool canStartAgain = IsStoryMission(RequestedMission()) && IsAlive() &&
                       !IsIndoors() && isStartKnown;

  if (canStartAgain) {
    startedMission = RequestedMission();
    wasScreenBlack = IsScreenBlack();
    missionStart = PlayerPosition();
    weaponsAtStart = CurrentWeapons();
    conditionAtStart = CurrentCondition();
    charge.MissionStarted(PlayerMoney());
  }

  offer.MissionStarted(canStartAgain);
  ContinueMissionLoad();
}

static void __cdecl UpdateScriptsAndOfferRestart() {
  originalUpdateScripts();
  charge.Update(IsAlive() && !IsArrested(), PlayerMoney());

  bool isPlayerDown = !IsAlive() || IsArrested();
  bool isSilentFailure = HasNoFailureText(startedMission) && isPlayerDown;

  GameMoment now = {FrameNumber(),
                    GameTime(),
                    IsMissionFailedShown(),
                    IsSuccessShown(),
                    IsMissionScriptActive(),
                    isSilentFailure,
                    IsArrested(),
                    CanRestart(),
                    restartKey.WasJustPressed()};

  switch (offer.Update(now)) {
    case RestartOffer::ShowMessage:
      ShowHelp("Press F6 to start the mission again.");
      break;
    case RestartOffer::Restart:
      RestartAsBefore();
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
