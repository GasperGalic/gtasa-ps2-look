#include <stdio.h>

#include <random>

#include "RestartOffer.logic.h"

struct World {
  RestartOffer offer;
  unsigned int frame = 100, time = 0, offerTime = 0;
  bool isMissionActive = false, isFlagSet = false, isFailureShown = false;
  bool isBusy = false, isArrested = false, isDown = false, isOffered = false;
  bool hasFailedMission = false, isSuccessShown = false;
  int restarts = 0;

  void StartMission() {
    isMissionActive = isFlagSet = true;
    isFailureShown = isOffered = hasFailedMission = isDown = false;
    isSuccessShown = false;
    offer.MissionStarted(true);
  }

  void EndMission(bool hasFailed) {
    isMissionActive = isFlagSet = false;
    isFailureShown = hasFailedMission = hasFailed;
    isSuccessShown = !hasFailed;
  }

  void PlayerDies() {
    isDown = true;
    if (!isMissionActive) return;

    EndMission(true);
    isFailureShown = false;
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
    isMissionActive = isFlagSet = isFailureShown = isDown = false;
    isOffered = hasFailedMission = isSuccessShown = false;
  }

  const char* Update(bool isKeyPressed) {
    bool canRestart = !isMissionActive && !isFlagSet && !isBusy && !isDown;
    GameMoment now = {frame++,         time,   isFailureShown, isSuccessShown,
                      isMissionActive, isDown, isArrested,     canRestart,
                      isKeyPressed};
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

    if (event >= 28 && event < 31) world.PlayerDies();
    if (event >= 31 && event < 40) world.isDown = false;

    world.time += random() % (event == 99 ? 40000 : 900);

    const char* problem = world.Update(random() % 4 == 0);
    if (problem) return problem;
  }

  restarts += world.restarts;
  return nullptr;
}

static World WorldInMission() {
  World world;
  world.StartMission();
  world.Update(false);

  return world;
}

static bool IsOfferedAfterHospital(World& world) {
  world.isDown = false;

  for (int step = 0; step < 3; step++) {
    world.time += RestartOffer::CalmTime;

    bool isWrongOffer = world.Update(false) != nullptr;
    if (isWrongOffer) return true;
  }

  return world.isOffered;
}

static bool IsOfferedAfterDeathInMission() {
  World world = WorldInMission();
  world.PlayerDies();
  world.Update(false);

  return IsOfferedAfterHospital(world);
}

static bool IsOfferedAfterDeathInFreePlay() {
  World world = WorldInMission();
  world.EndMission(false);
  world.Update(false);

  world.PlayerDies();
  world.Update(false);

  return IsOfferedAfterHospital(world);
}

static bool IsOfferedAfterDeathInLastMoment() {
  World world = WorldInMission();
  world.EndMission(false);
  world.PlayerDies();
  world.Update(false);

  return IsOfferedAfterHospital(world);
}

static bool IsOfferedAfterSuccessOfDeadPlayer() {
  World world = WorldInMission();
  world.isDown = true;
  world.Update(false);

  world.EndMission(false);
  world.Update(false);

  return IsOfferedAfterHospital(world);
}

static bool IsOfferedInMissionAfterSuccess() {
  World world = WorldInMission();
  world.EndMission(false);
  world.StartMission();
  world.isSuccessShown = true;
  world.Update(false);

  world.PlayerDies();
  world.Update(false);

  return IsOfferedAfterHospital(world);
}

static const char* PlayKnownGames() {
  if (!IsOfferedAfterDeathInMission())
    return "offers nothing after a death without the failure text";
  if (!IsOfferedInMissionAfterSuccess())
    return "offers nothing in a mission that follows a passed mission";
  if (IsOfferedAfterDeathInFreePlay())
    return "offers a passed mission after a death in free play";
  if (IsOfferedAfterDeathInLastMoment())
    return "offers a passed mission after a death in its last moment";
  if (IsOfferedAfterSuccessOfDeadPlayer())
    return "offers a mission that passed after the death";

  return nullptr;
}

int main() {
  const char* knownProblem = PlayKnownGames();
  if (knownProblem) {
    printf("The plugin %s.\n", knownProblem);
    return 1;
  }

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
