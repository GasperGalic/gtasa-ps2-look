#pragma once

struct SaveMoment {
  bool isAlive;
  bool isArrested;
  bool isMenuOpen;
  bool isCutscenePlaying;
  bool isMissionFlagSet;
  bool isMissionScriptActive;
  bool isControlTakenAway;
  bool isInVehicle;
  bool isIndoors;
  bool isOnGround;
};

struct SaveAnswer {
  bool canSave;
  const char* message;
};

inline SaveAnswer AnswerSaveKey(const SaveMoment& now) {
  const SaveAnswer ignore = {false, nullptr};

  if (!now.isAlive || now.isArrested) return ignore;
  if (now.isMenuOpen || now.isCutscenePlaying) return ignore;

  if (now.isMissionFlagSet || now.isMissionScriptActive)
    return {false, "You can't save during a mission."};

  if (now.isControlTakenAway) return ignore;

  if (now.isInVehicle) return {false, "Get out of the vehicle to save."};
  if (now.isIndoors) return {false, "Go outside to save here."};
  if (!now.isOnGround) return {false, "Stand still on the ground to save."};

  return {true, nullptr};
}
