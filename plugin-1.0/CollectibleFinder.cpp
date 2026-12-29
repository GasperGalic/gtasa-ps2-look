#include <string.h>

#include <algorithm>
#include <iterator>
#include <string>
#include <vector>

#include "CollectibleDistricts.logic.h"
#include "KeyPress.h"
#include "game/Collectibles.h"
#include "game/Districts.h"
#include "game/LargeMap.h"
#include "game/ScriptUpdate.h"
#include "game/Text.h"

using namespace SanAndreas10;

static UpdateScripts originalUpdateScripts;
static DrawMapIcons originalDrawMapIcons;

static KeyPress showKey(VK_F8);
static bool isShown = false;
static char settingsPath[MAX_PATH];

static Colour ColourOf(Collectible kind) {
  switch (kind) {
    case Collectible::GangTag:
      return {104, 176, 92};
    case Collectible::Snapshot:
      return {172, 203, 241};
    case Collectible::Horseshoe:
      return {226, 192, 99};
    default:
      return {225, 225, 225};
  }
}

static std::vector<DistrictArea> DistrictAreas() {
  std::vector<DistrictArea> areas;
  for (const DistrictData& district : Districts())
    areas.push_back({district.name, (float)district.left,
                     (float)district.bottom, (float)district.right,
                     (float)district.top});

  return areas;
}

static std::vector<CollectiblePlace> RemainingCollectibles() {
  std::vector<CollectiblePlace> places;

  for (const GangTagData& tag : GangTags()) {
    if (!IsTagFinished(tag.paint))
      places.push_back({Collectible::GangTag, tag.position.x, tag.position.y});
  }

  for (const PickupData& pickup : Pickups()) {
    Collectible kind = CollectibleInPickup(pickup.model, pickup.type);
    if (kind != Collectible::None && !pickup.isWaiting)
      places.push_back({kind, pickup.position.x, pickup.position.y});
  }

  return places;
}

static void DrawCount(const DistrictCount& count, NumberStyle& style) {
  const float numberWidth = 12.0f, numberHeight = 18.0f;
  int shownKinds =
      CollectibleKinds - (int)std::count(std::begin(count.remaining),
                                         std::end(count.remaining), 0);

  ScreenPoint centre = LargeMapToScreen(count.x, count.y);
  ScreenPoint screen = ScreenSize();
  if (!IsOnScreen(centre.x, screen.x) || !IsOnScreen(centre.y, screen.y))
    return;

  float halfWidth = shownKinds * numberWidth / 2 * ScreenUnit();
  float halfHeight = numberHeight / 2 * ScreenUnit();
  ScreenPoint place = {KeptOnScreen(centre.x, halfWidth, screen.x),
                       KeptOnScreen(centre.y, halfHeight, screen.y)};
  place.x -= (shownKinds - 1) * numberWidth / 2 * ScreenUnit();

  for (int kind = 0; kind < CollectibleKinds; kind++) {
    if (!count.remaining[kind]) continue;

    std::string number = std::to_string(count.remaining[kind]);
    style.Print(place, number.c_str(), ColourOf((Collectible)kind));
    place.x += numberWidth * ScreenUnit();
  }
}

static void __cdecl DrawIconsWithCounts() {
  originalDrawMapIcons();
  if (!isShown || !Player()) return;

  DrawingState plainDrawing;
  NumberStyle style;
  for (const DistrictCount& count :
       CountPerDistrict(DistrictAreas(), RemainingCollectibles()))
    DrawCount(count, style);
}

static void ChangeShown() {
  isShown = !isShown;

  WritePrivateProfileStringA("CollectibleFinder", "Show", isShown ? "1" : "0",
                             settingsPath);
  ShowHelp(isShown ? "Collectibles on the large map: on."
                   : "Collectibles on the large map: off.");
}

static void __cdecl UpdateScriptsAndShown() {
  originalUpdateScripts();
  if (!IsAlive() || IsMenuOpen() || IsCutscenePlaying()) return;
  if (showKey.WasJustPressed()) ChangeShown();
}

static void LoadSettings(HINSTANCE plugin) {
  GetModuleFileNameA(plugin, settingsPath, MAX_PATH);
  char* extension = strrchr(settingsPath, '.');
  if (!extension) return;
  strcpy(extension, ".ini");

  showKey.ChangeKey(
      GetPrivateProfileIntA("CollectibleFinder", "Key", VK_F8, settingsPath));
  isShown =
      GetPrivateProfileIntA("CollectibleFinder", "Show", 0, settingsPath) == 1;
}

BOOL WINAPI DllMain(HINSTANCE plugin, DWORD reason, LPVOID) {
  if (reason == DLL_PROCESS_ATTACH && IsRunning()) {
    LoadSettings(plugin);
    if (HookLargeMapIcons(&DrawIconsWithCounts, originalDrawMapIcons))
      HookScriptUpdate(&UpdateScriptsAndShown, originalUpdateScripts);
  }

  return TRUE;
}
