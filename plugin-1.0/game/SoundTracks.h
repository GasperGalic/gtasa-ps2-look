#pragma once
#include <vector>

#include "CallHook.h"

namespace SanAndreas10 {
typedef void(__thiscall* UpdateTrack)(DWORD track, int answer);

const DWORD UpdateAmbienceFunction = 0x4D76C0;
const DWORD UpdateCutsceneFunction = 0x4DBFB0;

const DWORD AmbienceWaitCall = 0x507250;
const DWORD AmbienceFrameCall = 0x5077FA;
const DWORD CutsceneFrameCall = 0x5077EF;
const DWORD CutsceneWaitCalls[] = {0x4DC10D, 0x5070C0, 0x507B60, 0x507F16,
                                   0x508014};

inline int TrackState(DWORD track) { return At<int>(track + 8); }
inline void CancelPlayRequest(DWORD track) { At<BYTE>(track) = 0; }

inline bool IsSoundFileMissing() {
  const DWORD stream = 0xB5F8B8 + 0xE14;

  const bool isRequested = At<BYTE>(stream + 0x12) != 0;
  const bool isThreadBusy = At<DWORD>(stream + 0x38 + 0xC) != 0;
  const bool hasNoFile = At<BYTE>(stream + 0x15) != 0;

  return hasNoFile && !isRequested && !isThreadBusy;
}

inline bool IsMarkedInFront() { return At<int>(0x8D621C) != 0; }
inline void MarkInFront() { At<int>(0x8D621C) = 1; }

inline std::vector<DWORD> TrackUpdateCalls() {
  std::vector<DWORD> calls = {AmbienceWaitCall, AmbienceFrameCall,
                              CutsceneFrameCall};
  calls.insert(calls.end(), std::begin(CutsceneWaitCalls),
               std::end(CutsceneWaitCalls));

  return calls;
}

inline bool AreTrackUpdatesOriginal() {
  for (DWORD call : CutsceneWaitCalls) {
    if (!CallsFunction(call, UpdateCutsceneFunction)) return false;
  }

  return CallsFunction(CutsceneFrameCall, UpdateCutsceneFunction) &&
         CallsFunction(AmbienceWaitCall, UpdateAmbienceFunction) &&
         CallsFunction(AmbienceFrameCall, UpdateAmbienceFunction);
}
}
