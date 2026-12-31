#pragma once

enum TrackStates { TrackPreparing = 1, TrackReady = 2, TrackStopping = 7 };
enum SoundAnswers { SoundReady = -2, SoundStopped = -6, SoundHasNoFile = -8 };

inline int AnswerForGame(int state, int answer) {
  bool isStopped = state == TrackStopping && answer == SoundHasNoFile;
  return isStopped ? SoundStopped : answer;
}

struct WaitMoment {
  int state;
  int answer;
  bool isFileMissing;
  unsigned int time;
  bool isInFront;
  bool isMarkedInFront;
};

struct WaitStep {
  int answer;
  bool mustMarkInFront;
  bool isLong;
  bool isGivenUp;
};

class SoundWait {
 public:
  static const unsigned int LongWait = 1000;
  static const unsigned int LongestWait = 10000;
  static const unsigned int LongestStep = 100;

  SoundWait() { Forget(); }

  void Forget() {
    isWaiting = false;
    lastTime = total = inFront = notMarked = withoutFile = 0;
  }

  WaitStep Check(const WaitMoment& now) {
    CountTime(now);

    WaitStep step = {AnswerForGame(now.state, now.answer), false, false, false};
    step.isLong = total >= LongWait;
    step.mustMarkInFront = notMarked >= LongWait;

    if (MustGiveUp(now)) {
      step.isGivenUp = true;
      step.answer = now.state == TrackStopping ? SoundStopped : SoundReady;
    }

    return step;
  }

 private:
  bool isWaiting;
  unsigned int lastTime, total, inFront, notMarked, withoutFile;

  static bool CanGiveUp(int state) {
    return state == TrackPreparing || state == TrackStopping;
  }

  bool MustGiveUp(const WaitMoment& now) const {
    if (!CanGiveUp(now.state)) return false;

    return inFront >= LongestWait || withoutFile >= LongWait;
  }

  void CountTime(const WaitMoment& now) {
    unsigned int step = isWaiting ? now.time - lastTime : 0;
    if (step > LongestStep) step = LongestStep;
    isWaiting = true;
    lastTime = now.time;

    total += step;
    if (now.isInFront) inFront += step;

    notMarked = now.isInFront && !now.isMarkedInFront ? notMarked + step : 0;

    if (!now.isFileMissing)
      withoutFile = 0;
    else if (now.isInFront)
      withoutFile += step;
  }
};
