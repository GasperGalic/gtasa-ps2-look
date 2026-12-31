#include "NightColours.logic.h"
#include "game/BuildingModels.h"

using namespace SanAndreas10;

static const BuildingCheck IsBuildingForGame =
    (BuildingCheck)BuildingCheckFunction;

static int __cdecl CheckBuilding(DWORD address) {
  const DWORD shape = ShapeOf(address);

  ModelPart part = {};
  part.isBuildingForGame = IsBuildingForGame(address) != 0;
  part.pipelineOwner = PipelineOwner(address);
  part.hasDayColours = HasDayColours(shape);
  part.hasNightColours = HasNightColours(shape);

  return IsBuilding(part);
}

static void HookBuildingChecks() {
  if (!AreBuildingChecksOriginal()) return;

  for (DWORD call : BuildingCheckCalls) RedirectCall(call, &CheckBuilding);
}

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
  if (reason == DLL_PROCESS_ATTACH && IsRunning()) HookBuildingChecks();
  return TRUE;
}
