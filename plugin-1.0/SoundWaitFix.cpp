#include "GameFocus.h"
#include "SoundWait.logic.h"
#include "game/SoundTracks.h"

using namespace SanAndreas10;

static const UpdateTrack UpdateAmbience = (UpdateTrack)UpdateAmbienceFunction;
static const UpdateTrack UpdateCutscene = (UpdateTrack)UpdateCutsceneFunction;

static SoundWait wait;
static bool isCutsceneSilent;

static WaitMoment CurrentMoment(DWORD track, int answer) {
  WaitMoment now = {};
  now.state = TrackState(track);
  now.answer = answer;
  now.isFileMissing = IsSoundFileMissing();
  now.time = GetTickCount();
  now.isInFront = IsGameFocused();
  now.isMarkedInFront = IsMarkedInFront();

  return now;
}

static bool UpdateWaitingTrack(UpdateTrack update, DWORD track, int answer) {
  const WaitMoment now = CurrentMoment(track, answer);
  const WaitStep step = wait.Check(now);

  if (step.isLong) DisableProcessWindowsGhosting();
  if (step.mustMarkInFront) MarkInFront();

  update(track, step.answer);
  if (TrackState(track) != now.state) wait.Forget();

  return step.isGivenUp && now.state == TrackPreparing;
}

static void __fastcall WaitForAmbience(DWORD track, DWORD, int answer) {
  UpdateWaitingTrack(UpdateAmbience, track, answer);
}

static void __fastcall WaitForCutscene(DWORD track, DWORD, int answer) {
  isCutsceneSilent = UpdateWaitingTrack(UpdateCutscene, track, answer);
}

static void __fastcall UpdateAmbienceInFrame(DWORD track, DWORD, int answer) {
  UpdateAmbience(track, AnswerForGame(TrackState(track), answer));
}

static void __fastcall UpdateCutsceneInFrame(DWORD track, DWORD, int answer) {
  const int state = TrackState(track);
  if (state != TrackReady) isCutsceneSilent = false;
  if (isCutsceneSilent) CancelPlayRequest(track);

  UpdateCutscene(track, AnswerForGame(state, answer));
}

static void HookTrackUpdates() {
  if (!AreTrackUpdatesOriginal()) return;

  RedirectCall(AmbienceWaitCall, &WaitForAmbience);
  RedirectCall(AmbienceFrameCall, &UpdateAmbienceInFrame);
  RedirectCall(CutsceneFrameCall, &UpdateCutsceneInFrame);

  for (DWORD call : CutsceneWaitCalls) RedirectCall(call, &WaitForCutscene);
}

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
  if (reason == DLL_PROCESS_ATTACH && IsRunning()) HookTrackUpdates();
  return TRUE;
}
