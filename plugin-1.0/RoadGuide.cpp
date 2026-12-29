#include <string.h>

#include "GpsLine.logic.h"
#include "GpsTarget.logic.h"
#include "KeyPress.h"
#include "RoadArchive.h"
#include "RouteStart.logic.h"
#include "game/LargeMap.h"
#include "game/Minimap.h"
#include "game/ScriptUpdate.h"
#include "game/Text.h"

using namespace SanAndreas10;

const Colour MarkerColour = {181, 24, 24};
const Colour MissionColour = {226, 192, 99};
const Colour OutlineColour = {0, 0, 0};

const float LineWidth = 2.6f, OutlineWidth = 4.2f;
const DWORD TimeBetweenSearches = 500;

static UpdateScripts originalUpdateScripts;
static DrawMinimap originalDrawMinimap;
static DrawMapIcons originalDrawMapIcons;

static KeyPress modeKey(VK_F7);
static GpsMode mode = GpsMode::Off;
static char settingsPath[MAX_PATH];

static RoadMap roads;
static bool areRoadsRead = false;
static std::vector<Place> route;
static GpsTarget target;
static DWORD lastSearch = 0;

static Place PlaceOf(const Position& position) {
  return {position.x, position.y, position.z};
}

static const char* ModeMessage() {
  switch (mode) {
    case GpsMode::MarkerOnly:
      return "GPS: your marker.";
    case GpsMode::AllTargets:
      return "GPS: your marker and missions.";
    default:
      return "GPS: off.";
  }
}

static void ReadRoads() {
  if (areRoadsRead) return;
  areRoadsRead = true;

  char path[MAX_PATH];
  GetModuleFileNameA(NULL, path, MAX_PATH);
  char* name = strrchr(path, '\\');
  if (!name || strcpy_s(name, path + MAX_PATH - name, "\\models\\gta3.img"))
    return;

  roads = ReadRoadsFromArchive(path);
}

static void ChangeMode() {
  mode = NextMode(mode);
  lastSearch = 0;
  route.clear();

  char number[] = {(char)('0' + (int)mode), 0};
  WritePrivateProfileStringA("RoadGuide", "Mode", number, settingsPath);
  ShowHelp(ModeMessage());
}

static void __cdecl UpdateScriptsAndMode() {
  originalUpdateScripts();
  if (!IsAlive() || IsMenuOpen() || IsCutscenePlaying()) return;
  if (modeKey.WasJustPressed()) ChangeMode();
}

static std::vector<MapIcon> IconsOnMap() {
  std::vector<MapIcon> icons;

  for (int i = 0; i < MapIconCount; i++) {
    MapIconData icon;
    if (ReadMapIcon(i, icon))
      icons.push_back(
          {PlaceOf(icon.position), icon.picture, icon.isShownOnlyNearby});
  }

  return icons;
}

static void SearchRoute(const Place& player) {
  route.clear();
  target = ChooseTarget(IconsOnMap(), mode, player);
  if (!target.exists) return;

  ReadRoads();
  if (roads.empty()) return;

  const Place& goal = target.place;
  int end = NearestPoint(roads, goal.x, goal.y, goal.z, !target.isPlayerMarker);
  route = RouteFrom(roads, player, end);
}

static void UpdateRoute(const Place& player) {
  DWORD now = GetTickCount();
  if (lastSearch && now - lastSearch < TimeBetweenSearches) return;

  lastSearch = now;
  SearchRoute(player);
}

static void DrawPieces(const std::vector<Piece>& pieces, float width,
                       const Colour& colour) {
  FlatLine corners;
  for (const Piece& piece : pieces)
    AddThickPiece(corners, piece, width * ScreenUnit());

  std::vector<ScreenPoint> triangles;
  for (const FlatPoint& corner : corners)
    triangles.push_back({corner.x, corner.y});
  DrawTriangles(triangles, colour);
}

static void DrawLine(const std::vector<Piece>& pieces) {
  DrawingState plainDrawing;
  DrawPieces(pieces, OutlineWidth, OutlineColour);
  DrawPieces(pieces, LineWidth,
             target.isPlayerMarker ? MarkerColour : MissionColour);
}

static std::vector<Piece> PiecesOnMinimap(const FlatLine& line) {
  FlatLine onMap;
  for (const FlatPoint& point : line) {
    ScreenPoint place = MinimapPoint(point.x, point.y);
    onMap.push_back({place.x, place.y});
  }

  const float mapRadius = 0.97f;
  std::vector<Piece> pieces = PiecesInCircle(onMap, mapRadius);

  for (Piece& piece : pieces) {
    ScreenPoint start = MinimapToScreen(piece.start.x, piece.start.y);
    ScreenPoint end = MinimapToScreen(piece.end.x, piece.end.y);
    piece = {{start.x, start.y}, {end.x, end.y}};
  }

  return pieces;
}

static std::vector<Piece> PiecesOnLargeMap(const FlatLine& line) {
  FlatLine onScreen;
  for (const FlatPoint& point : line) {
    ScreenPoint place = LargeMapToScreen(point.x, point.y);
    onScreen.push_back({place.x, place.y});
  }

  return PiecesOf(onScreen);
}

static void __cdecl DrawMinimapWithRoute() {
  originalDrawMinimap();
  if (mode == GpsMode::Off || !IsAlive()) return;
  if (!IsInRoadVehicle() || IsIndoors()) return;

  Place player = PlaceOf(PlayerPosition());
  UpdateRoute(player);
  DrawLine(PiecesOnMinimap(LineFrom(player, route)));
}

static void DrawRouteOnLargeMap() {
  if (mode == GpsMode::Off || !IsAlive() || IsIndoors()) return;
  if (IsInVehicle() && !IsInRoadVehicle()) return;

  Place player = PlaceOf(PlayerPosition());
  UpdateRoute(player);
  DrawLine(PiecesOnLargeMap(LineFrom(player, route)));
}

static void __cdecl DrawRouteBelowMapIcons() {
  DrawRouteOnLargeMap();
  originalDrawMapIcons();
}

static void LoadSettings(HINSTANCE plugin) {
  GetModuleFileNameA(plugin, settingsPath, MAX_PATH);
  char* extension = strrchr(settingsPath, '.');
  if (!extension) return;
  strcpy(extension, ".ini");

  modeKey.ChangeKey(
      GetPrivateProfileIntA("RoadGuide", "Key", VK_F7, settingsPath));

  int saved = GetPrivateProfileIntA("RoadGuide", "Mode", 0, settingsPath);
  if (saved == 1 || saved == 2) mode = (GpsMode)saved;
}

BOOL WINAPI DllMain(HINSTANCE plugin, DWORD reason, LPVOID) {
  if (reason == DLL_PROCESS_ATTACH && IsRunning()) {
    LoadSettings(plugin);
    if (HookMinimap(&DrawMinimapWithRoute, originalDrawMinimap) &&
        HookScriptUpdate(&UpdateScriptsAndMode, originalUpdateScripts))
      HookLargeMapIcons(&DrawRouteBelowMapIcons, originalDrawMapIcons);
  }

  return TRUE;
}
