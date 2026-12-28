#include <math.h>

#include "game/Text.h"

using namespace SanAndreas10;

const int StepsPerSide = 8;
const int StepsBetweenOriginalCopies = StepsPerSide / 2;

const float OriginalCopies = 8.0f;
const float AllCopies = StepsPerSide * 4.0f;

static float right, top;

static float Between(float first, float last, int step) {
  return first + (last - first) * step / StepsPerSide;
}

static bool HasOriginalCopy(int step) {
  return step % StepsBetweenOriginalCopies == 0;
}

static BYTE OpacityOfEachCopy(BYTE originalOpacity) {
  float transparency = 1.0f - originalOpacity / 255.0f;
  return (BYTE)(255.0f *
                    (1.0f - powf(transparency, OriginalCopies / AllCopies)) +
                0.5f);
}

static void __cdecl PrintTopRightCopy(float x, float y, const char* start,
                                      const char* end, float spaceWidth) {
  right = x;
  top = y;

  SetTextOpacity(OpacityOfEachCopy(TextOpacity()));
  Print(x, y, start, end, spaceWidth);
}

static void __cdecl PrintBottomLeftAndMissingCopies(float left, float bottom,
                                                    const char* start,
                                                    const char* end,
                                                    float spaceWidth) {
  Print(left, bottom, start, end, spaceWidth);

  for (int step = 1; step < StepsPerSide; step++) {
    if (HasOriginalCopy(step)) continue;

    float x = Between(left, right, step);
    float y = Between(top, bottom, step);

    Print(x, top, start, end, spaceWidth);
    Print(x, bottom, start, end, spaceWidth);
    Print(left, y, start, end, spaceWidth);
    Print(right, y, start, end, spaceWidth);
  }
}

static void HookOutlineCopies() {
  if (!CallsPrint(TopRightCopyCall) || !CallsPrint(BottomLeftCopyCall)) return;

  if (RedirectCall(TopRightCopyCall, &PrintTopRightCopy))
    RedirectCall(BottomLeftCopyCall, &PrintBottomLeftAndMissingCopies);
}

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
  if (reason == DLL_PROCESS_ATTACH && IsRunning()) HookOutlineCopies();
  return TRUE;
}
