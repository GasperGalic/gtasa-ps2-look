#include <stdio.h>

#include "SoundWait.logic.h"

static const int SoundStopping = -7;
static const unsigned int TimeStep = 10;
static const unsigned int TwoMinutes = 120000;

static bool Expect(bool isTrue, const char* promise) {
  if (!isTrue) printf("Not true: %s.\n", promise);
  return isTrue;
}

struct Result {
  unsigned int givenUpAfter;
  unsigned int markedAfter;
  int lastAnswer;
};

static Result WaitWith(SoundWait& wait, WaitMoment now, unsigned int duration) {
  Result result = {duration, duration, 0};

  for (unsigned int time = 0; time < duration; time += TimeStep) {
    WaitStep step = wait.Check(now);
    result.lastAnswer = step.answer;

    if (step.mustMarkInFront && result.markedAfter == duration)
      result.markedAfter = time;

    if (step.isGivenUp) {
      result.givenUpAfter = time;
      break;
    }

    now.time += TimeStep;
  }

  return result;
}

static Result Wait(const WaitMoment& now) {
  SoundWait wait;
  return WaitWith(wait, now, TwoMinutes);
}

static bool TestMissingFile() {
  const unsigned int start = 5000;
  const Result cutscene =
      Wait({TrackPreparing, SoundHasNoFile, true, start, true, true});

  return Expect(AnswerForGame(TrackStopping, SoundHasNoFile) == SoundStopped,
                "a sound without a file counts as stopped") &&
         Expect(AnswerForGame(TrackPreparing, SoundHasNoFile) == SoundHasNoFile,
                "a sound that starts does not count as stopped") &&
         Expect(AnswerForGame(TrackStopping, SoundStopping) == SoundStopping,
                "other answers stay as they are") &&
         Expect(cutscene.givenUpAfter == SoundWait::LongWait &&
                    cutscene.lastAnswer == SoundReady,
                "a cutscene without a sound file starts after one second");
}

static bool TestSlowFile() {
  const unsigned int slowOpen = 3 * SoundWait::LongWait;
  const unsigned int shortWait = SoundWait::LongWait / 2;

  SoundWait wait;
  const Result opening = WaitWith(
      wait, {TrackPreparing, SoundHasNoFile, false, 0, true, true}, slowOpen);
  const Result failed = WaitWith(
      wait, {TrackPreparing, SoundHasNoFile, true, slowOpen, true, true},
      shortWait);

  const Result endless =
      Wait({TrackPreparing, SoundHasNoFile, false, 0, true, true});

  return Expect(opening.givenUpAfter == slowOpen,
                "a file that opens slowly keeps its sound") &&
         Expect(failed.givenUpAfter == shortWait,
                "the time of a slow file does not count as a missing file") &&
         Expect(endless.givenUpAfter == SoundWait::LongestWait,
                "a file that never opens has the longest wait");
}

static bool TestLimit() {
  const unsigned int nearClockEnd = 0u - SoundWait::LongWait;
  const Result stop =
      Wait({TrackStopping, SoundStopping, false, nearClockEnd, true, true});
  const Result start =
      Wait({TrackPreparing, SoundStopping, false, 0, true, true});
  const Result other = Wait({TrackReady, SoundStopping, false, 0, true, true});

  return Expect(stop.givenUpAfter == SoundWait::LongestWait &&
                    stop.lastAnswer == SoundStopped,
                "a load continues after the longest wait") &&
         Expect(start.givenUpAfter == SoundWait::LongestWait &&
                    start.lastAnswer == SoundReady,
                "a cutscene starts after the longest wait") &&
         Expect(other.givenUpAfter == TwoMinutes,
                "only a start or a stop of a sound has a limit");
}

static bool TestBackground() {
  SoundWait wait;
  const Result away = WaitWith(
      wait, {TrackStopping, SoundStopping, false, 0, false, false}, TwoMinutes);
  const Result back = WaitWith(
      wait, {TrackStopping, SoundStopping, false, TwoMinutes, true, false},
      TwoMinutes);
  const Result missing =
      Wait({TrackPreparing, SoundHasNoFile, true, 0, false, false});

  return Expect(away.givenUpAfter == TwoMinutes &&
                    away.markedAfter == TwoMinutes &&
                    missing.givenUpAfter == TwoMinutes,
                "nothing changes while the game is in the background") &&
         Expect(back.markedAfter >= SoundWait::LongWait - TimeStep &&
                    back.markedAfter < back.givenUpAfter,
                "the game first learns that it is in front again");
}

static bool TestPause() {
  SoundWait wait;
  WaitMoment now = {TrackStopping, SoundStopping, false, 0, true, true};
  wait.Check(now);

  now.time += TwoMinutes;
  const bool isGivenUpAfterPause = wait.Check(now).isGivenUp;

  WaitWith(wait, now, SoundWait::LongestWait - 2 * SoundWait::LongestStep);
  wait.Forget();
  const Result next = WaitWith(wait, now, SoundWait::LongestWait);

  return Expect(!isGivenUpAfterPause,
                "a pause of the computer does not count as a wait") &&
         Expect(next.givenUpAfter == SoundWait::LongestWait,
                "each wait starts from zero");
}

int main() {
  if (!TestMissingFile() || !TestSlowFile() || !TestLimit() ||
      !TestBackground() || !TestPause())
    return 1;

  printf("Sound wait: no endless wait, no change in the background\n");
  return 0;
}
