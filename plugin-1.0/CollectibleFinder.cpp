#include <string.h>

#include "CollectibleMarks.logic.h"
#include "KeyPress.h"
#include "game/Collectibles.h"
#include "game/ScriptUpdate.h"
#include "game/Text.h"

using namespace SanAndreas10;

const int IconSize = 1;

static UpdateScripts originalUpdateScripts;
static DrawMinimap originalDrawMinimap;

static KeyPress showKey(VK_F8);
static bool isShown = false;
static char settingsPath[MAX_PATH];

static Colour ColourOf(Collectible kind) {
  switch (kind) {
    case Collectible::GangTag:
      return {54, 104, 44};
    case Collectible::Snapshot:
      return {172, 203, 241};
    case Collectible::Horseshoe:
      return {226, 192, 99};
    default:
      return {225, 225, 225};
  }
}

static IconShape ShapeFor(HeightMark mark) {
  switch (mark) {
    case HeightMark::Higher:
      return IconShape::Higher;
    case HeightMark::Lower:
      return IconShape::Lower;
    default:
      return IconShape::SameHeight;
  }
}

static void DrawCollectible(Collectible kind, const Position& position,
                            float playerHeight) {
  ScreenPoint onMap = MinimapPoint(position.x, position.y);
  if (!IsOnMinimap(onMap.x, onMap.y)) return;

  IconShape shape = ShapeFor(HeightMarkFor(position.z, playerHeight));
  DrawMinimapIcon(MinimapToScreen(onMap.x, onMap.y), IconSize, ColourOf(kind),
                  shape);
}

static void DrawCollectibles() {
  float playerHeight = PlayerPosition().z;
  DrawingState plainDrawing;

  for (const GangTagData& tag : GangTags()) {
    if (!IsTagFinished(tag.paint))
      DrawCollectible(Collectible::GangTag, tag.position, playerHeight);
  }

  for (const PickupData& pickup : Pickups()) {
    Collectible kind = CollectibleInPickup(pickup.model, pickup.type);
    if (kind != Collectible::None && !pickup.isWaiting)
      DrawCollectible(kind, pickup.position, playerHeight);
  }
}

static void __cdecl DrawMinimapWithCollectibles() {
  originalDrawMinimap();
  if (isShown && IsAlive() && !IsIndoors()) DrawCollectibles();
}

static void ChangeShown() {
  isShown = !isShown;

  WritePrivateProfileStringA("CollectibleFinder", "Show", isShown ? "1" : "0",
                             settingsPath);
  ShowHelp(isShown ? "Collectibles near you: on." : "Collectibles: off.");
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
    if (HookMinimap(&DrawMinimapWithCollectibles, originalDrawMinimap))
      HookScriptUpdate(&UpdateScriptsAndShown, originalUpdateScripts);
  }

  return TRUE;
}
