#pragma once
#include "BuildingModels.h"
#include "DrawStates.h"
#include "GraphicsStart.h"
#include "LargeMap.h"
#include "Letters.h"
#include "Minimap.h"
#include "Mission.h"
#include "Models.h"
#include "SaveFolder.h"
#include "ScriptUpdate.h"
#include "SoundTracks.h"
#include "Text.h"

namespace SanAndreas10 {
static BYTE gameMemory[9 * 1024 * 1024];
const DWORD OtherTimestamp = ExeTimestamp + 1;
const char StandInSaveFolder[] = "\\GTA San Andreas User Files";

inline bool IsInGameMemory(DWORD address) {
  DWORD start = (DWORD)gameMemory;
  return address >= start && address + 8 < start + sizeof gameMemory;
}

inline void PlaceCall(DWORD call, DWORD function) {
  At<BYTE>(call) = CallOpcode;
  At<DWORD>(call + 1) = function - (call + CallLength);
}

inline bool PlaceGameCode() {
  const DWORD places[] = {
      ScriptUpdateCall,       TopRightCopyCall,    BottomLeftCopyCall,
      MissionLoadCall,        MinimapCall,         SaveFolderNameReference,
      LargeMapIconsCall,      SignTextureFunction, PlateTextureFunction,
      MakeSaveFolderFunction, SaveFolderNameCopy,  RenderEntityFunction,
      FlushStatesFunction,    GraphicsStartCall};

  for (DWORD place : places) {
    if (!IsInGameMemory(place)) return false;
  }

  for (DWORD call : TrackUpdateCalls()) {
    if (!IsInGameMemory(call)) return false;
  }

  for (DWORD call : BuildingCheckCalls) {
    if (!IsInGameMemory(call)) return false;
    PlaceCall(call, BuildingCheckFunction);
  }

  PlaceCall(ScriptUpdateCall, SuspendTimer);
  PlaceCall(GraphicsStartCall, SuspendTimer);
  PlaceCall(TopRightCopyCall, (DWORD)Print);
  PlaceCall(BottomLeftCopyCall, (DWORD)Print);
  PlaceCall(MissionLoadCall, SuspendTimer);
  PlaceCall(MinimapCall, SuspendTimer);
  PlaceCall(LargeMapIconsCall, SuspendTimer);
  PlaceCall(AmbienceWaitCall, UpdateAmbienceFunction);
  PlaceCall(AmbienceFrameCall, UpdateAmbienceFunction);
  PlaceCall(CutsceneFrameCall, UpdateCutsceneFunction);
  for (DWORD call : CutsceneWaitCalls) PlaceCall(call, UpdateCutsceneFunction);

  memcpy((void*)SignTextureFunction, SignTextureStart, JumpLength);
  memcpy((void*)PlateTextureFunction, PlateTextureStart, JumpLength);
  memcpy((void*)RenderEntityFunction, RenderEntityStart, JumpLength);
  memcpy((void*)FlushStatesFunction, FlushStatesStart, JumpLength);
  memcpy((void*)SaveFolderNameCopy, OriginalNameCopy, sizeof OriginalNameCopy);
  At<DWORD>(SaveFolderNameReference) = (DWORD)StandInSaveFolder;

  return true;
}

inline bool SetTimestamp(DWORD timestamp) {
  IMAGE_DOS_HEADER* dos = (IMAGE_DOS_HEADER*)ImageBase;
  IMAGE_NT_HEADERS* nt = (IMAGE_NT_HEADERS*)(ImageBase + dos->e_lfanew);
  return OverwritePointer((DWORD)&nt->FileHeader.TimeDateStamp, timestamp);
}
}
