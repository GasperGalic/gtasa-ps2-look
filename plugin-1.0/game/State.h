#pragma once
#include "Memory.h"

namespace SanAndreas10 {
struct Position {
  float x, y, z;
};

inline DWORD Player() { return At<DWORD>(0xB6F5F0); }
inline int PlayerMoney() { return At<int>(0xB7CD98 + 0xB8); }
inline bool IsAlive() { return Player() && At<float>(Player() + 0x540) > 0.0f; }
inline float PlayerHealth() { return At<float>(Player() + 0x540); }
inline float PlayerArmour() { return At<float>(Player() + 0x548); }
inline bool IsArrested() { return At<BYTE>(0xB7CD98 + 0xDC) == 2; }
inline bool IsOnGround() { return At<DWORD>(Player() + 0x46C) & 1; }
inline bool IsInVehicle() { return At<DWORD>(0xBA18FC) != 0; }
inline bool IsInRoadVehicle() {
  if (!IsInVehicle()) return false;

  enum { Car, MonsterTruck, QuadBike, Bike = 9, Bicycle = 10 };
  switch (At<int>(At<DWORD>(0xBA18FC) + 0x594)) {
    case Car:
    case MonsterTruck:
    case QuadBike:
    case Bike:
    case Bicycle:
      return true;
  }
  return false;
}

inline bool IsIndoors() { return At<DWORD>(0xB72914) != 0; }
inline bool IsMenuOpen() { return At<BYTE>(0xBA67A4) != 0; }
inline bool IsCutscenePlaying() { return At<BYTE>(0xB5F851) != 0; }
inline bool IsControlTakenAway() { return At<WORD>(0xB73458 + 0x10E) != 0; }
inline bool IsSaveMenuRequested() { return At<BYTE>(0xBA67A7) != 0; }
inline void OpenSaveMenu() { At<BYTE>(0xBA67A7) = 1; }

inline DWORD FrameNumber() { return At<DWORD>(0xB7CB4C); }
inline DWORD GameTime() { return At<DWORD>(0xB7CB84); }

inline Position PlayerPosition() {
  DWORD matrix = At<DWORD>(Player() + 0x14);
  Position position = {At<float>(matrix + 0x30), At<float>(matrix + 0x34),
                       At<float>(matrix + 0x38)};

  return position;
}

inline int FadeStatus() {
  typedef int(__thiscall * ReadFadeStatus)(void* camera);
  return ((ReadFadeStatus)0x50AE20)((void*)0xB6F028);
}

inline bool IsScreenVisible() { return FadeStatus() == 0; }
inline bool IsScreenBlack() { return FadeStatus() == 2; }

inline WORD MissionFlagOffset() { return At<WORD>(0xA476AC); }

inline bool IsMissionFlagSet() {
  typedef bool(__cdecl * IsPlayerOnMission)();
  return ((IsPlayerOnMission)0x464D50)();
}

inline bool IsMissionScriptActive() {
  const int scriptLimit = 200;
  DWORD script = At<DWORD>(0xA8B42C);

  for (int count = 0; script && count < scriptLimit; count++) {
    if (At<BYTE>(script + 0xDC)) return true;
    script = At<DWORD>(script);
  }

  return false;
}
}
