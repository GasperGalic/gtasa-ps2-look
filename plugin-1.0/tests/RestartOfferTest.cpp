#include <stdio.h>

#include <random>

#include "RestartOffer.logic.h"

struct World {
  RestartOffer offer;
  unsigned int frame = 100, time = 0, offerTime = 0;
  bool isMissionActive = false, isFlagSet = false, isFailureShown = false;
  bool isBusy = false, isArrested = false, isOffered = false;
  bool hasFailedMission = false;
  int restarts = 0;

  void StartMission() {
    isMissionActive = isFlagSet = true;
    isFailureShown = isOffered = hasFailedMission = false;
    offer.MissionStarted(true);
  }

  void EndMission(bool hasFailed) {
    isMissionActive = isFlagSet = false;
    isFailureShown = hasFailedMission = hasFailed;
  }

  void LoadEarlierGame() {
    frame = 0;
    ForgetMission();
  }

  void LoadLaterGame() {
    const unsigned int minute = 60 * 1000;
    frame += 100 * minute;
    time += 100 * minute;
    ForgetMission();
  }

  void ForgetMission() {
    isMissionActive = isFlagSet = isFailureShown = false;
    isOffered = hasFailedMission = false;
  }

  const char* Update(bool isKeyPressed) {
    bool canRestart = !isMissionActive && !isFlagSet && !isBusy;
    GameMoment now = {frame++,    time,       isFailureShown,
                      isArrested, canRestart, isKeyPressed};
    RestartOffer::Action action = offer.Update(now);

    if (action == RestartOffer::Nothing) return nullptr;
    if (!canRestart) return "acted while a restart was not possible";
    if (isArrested) return "acted while the police arrested CJ";
    if (!hasFailedMission) return "acted without a failed mission";

    if (action == RestartOffer::ShowMessage) {
      if (isOffered) return "showed the message two times";
      isOffered = true;
      offerTime = time;
      return nullptr;
    }

    if (!isOffered) return "restarted without an offer";
    if (!isKeyPressed) return "restarted without a key";
    if (time - offerTime > RestartOffer::Duration) return "restarted too late";

    restarts++;
    StartMission();
    return nullptr;
  }
};

static const char* PlayRandomGame(unsigned int seed, int& restarts) {
  std::mt19937 random(seed);
  World world;

  for (int step = 0; step < 2000; step++) {
    unsigned int event = random() % 100;

    if (event < 5 && !world.isFlagSet) world.StartMission();
    if (event >= 5 && event < 15 && world.isMissionActive)
      world.EndMission(event < 12);
    if (event == 15) world.LoadEarlierGame();
    if (event == 16) world.isFailureShown = false;
    if (event >= 17 && event < 22) world.isBusy = !world.isBusy;
    if (event == 22) world.LoadLaterGame();
    if (event >= 23 && event < 28) world.isArrested = !world.isArrested;

    world.time += random() % (event == 99 ? 40000 : 900);

    const char* problem = world.Update(random() % 4 == 0);
    if (problem) return problem;
  }

  restarts += world.restarts;
  return nullptr;
}

int main() {
  const unsigned int games = 2000;
  int restarts = 0;

  for (unsigned int seed = 0; seed < games; seed++) {
    const char* problem = PlayRandomGame(seed, restarts);
    if (problem) {
      printf("Game %u: the plugin %s.\n", seed, problem);
      return 1;
    }
  }

  printf("Random games: %u, restarts: %d\n", games, restarts);
  return restarts > 0 ? 0 : 1;
}
