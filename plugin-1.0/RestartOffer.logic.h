#pragma once

struct GameMoment {
  unsigned int frame;
  unsigned int time;
  bool isFailureShown;
  bool isSuccessShown;
  bool isMissionRunning;
  bool isSilentFailure;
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

  RestartOffer()
      : lastFrame(0),
        lastTime(0),
        wasFailureShown(false),
        wasSuccessShown(false),
        wasMissionRunning(false),
        isFirstUpdate(false) {
    Forget();
  }

  void MissionStarted(bool canStartAgain) {
    Forget();
    isFirstUpdate = true;
    if (canStartAgain) state = Started;
  }

  Action Update(const GameMoment& now) {
    if (IsOtherGame(now)) Forget();
    lastFrame = now.frame;
    lastTime = now.time;

    bool isNewSuccess = now.isSuccessShown && !wasSuccessShown;
    bool isOfMissionBefore = isFirstUpdate;
    if (isNewSuccess && !isOfMissionBefore) Forget();

    if (state == Started && HasJustFailed(now)) state = Failed;

    wasFailureShown = now.isFailureShown;
    wasSuccessShown = now.isSuccessShown;
    isFirstUpdate = false;
    wasMissionRunning = now.isMissionRunning;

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
  bool wasFailureShown, wasSuccessShown, wasMissionRunning, isFirstUpdate;

  void Forget() {
    state = NoMission;
    isCalm = false;
    calmStart = offerStart = 0;
  }

  bool HasJustFailed(const GameMoment& now) const {
    bool isNewFailure = now.isFailureShown && !wasFailureShown;
    bool isInMission = now.isMissionRunning || wasMissionRunning;

    return isNewFailure || (now.isSilentFailure && isInMission);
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
