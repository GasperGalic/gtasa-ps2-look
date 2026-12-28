#pragma once

struct GameMoment {
  unsigned int frame;
  unsigned int time;
  bool isFailureShown;
  bool isArrested;
  bool canRestart;
  bool isKeyPressed;
};

class RestartOffer {
 public:
  enum Action { Nothing, ShowMessage, Restart };
  static const unsigned int CalmTime = 1500;
  static const unsigned int Duration = 30000;
  static const unsigned int LongestTimeStep = 60000;

  RestartOffer() : lastFrame(0), lastTime(0), wasFailureShown(false) {
    Forget();
  }

  void MissionStarted(bool canStartAgain) {
    Forget();
    if (canStartAgain) state = Started;
  }

  Action Update(const GameMoment& now) {
    if (IsOtherGame(now)) Forget();
    lastFrame = now.frame;
    lastTime = now.time;

    bool hasJustFailed = now.isFailureShown && !wasFailureShown;
    wasFailureShown = now.isFailureShown;
    if (state == Started && hasJustFailed) state = Failed;

    if (state != Failed && state != Offered) return Nothing;

    if (state == Offered && now.time - offerStart > Duration) {
      Forget();
      return Nothing;
    }

    if (!IsCalmLongEnough(now)) return Nothing;

    return state == Failed ? Show(now) : AnswerKey(now);
  }

 private:
  enum State { NoMission, Started, Failed, Offered };
  State state;
  bool isCalm;
  unsigned int calmStart, offerStart, lastFrame, lastTime;
  bool wasFailureShown;

  void Forget() {
    state = NoMission;
    isCalm = false;
    calmStart = offerStart = 0;
  }

  bool IsOtherGame(const GameMoment& now) const {
    return now.frame < lastFrame || now.time - lastTime > LongestTimeStep;
  }

  bool IsCalmLongEnough(const GameMoment& now) {
    bool canRestart = now.canRestart && !now.isArrested;
    if (canRestart && !isCalm) calmStart = now.time;
    isCalm = canRestart;

    return isCalm && now.time - calmStart >= CalmTime;
  }

  Action Show(const GameMoment& now) {
    state = Offered;
    offerStart = now.time;
    return ShowMessage;
  }

  Action AnswerKey(const GameMoment& now) {
    if (!now.isKeyPressed) return Nothing;

    Forget();
    return Restart;
  }
};
