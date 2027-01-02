#pragma once
#include <string.h>

#include "State.h"
#include "Weapons.h"

namespace SanAndreas10 {
class GameScript {
 public:
  GameScript() : length(0) {}

  void SetMissionFlag() {
    Command(0x0004);
    Variable(MissionFlagOffset());
    Byte(1);
  }

  void TakeControlAway() {
    Command(0x01B4);
    Variable(PlayerVariable);
    Byte(0);
  }

  void FadeToBlack(short milliseconds) {
    Command(0x0169);
    Byte(0);
    Byte(0);
    Byte(0);

    Command(0x016A);
    Word(milliseconds);
    Byte(0);
  }

  void ShowScreen(short milliseconds) {
    Command(0x016A);
    Word(milliseconds);
    Byte(1);
  }

  void Wait(short milliseconds) {
    Command(0x0001);
    Word(milliseconds);
  }

  void ClearWantedLevel() {
    Command(0x0110);
    Variable(PlayerVariable);
  }

  void PlacePlayer(const Position& position) {
    Command(0x00A1);
    Variable(CharacterVariable);
    Coordinates(position);
  }

  void LeaveVehicleAndPlacePlayer(const Position& position) {
    Command(0x0362);
    Variable(CharacterVariable);
    Coordinates(position);
  }

  void StopPlayerActions() {
    Command(0x0687);
    Variable(CharacterVariable);
  }

  void GiveWeapon(const HeldWeapon& weapon) {
    int model = ModelOfWeapon(weapon.type);

    Command(0x0247);
    Word((short)model);
    Command(0x038B);

    Command(0x01B2);
    Variable(CharacterVariable);
    Byte((BYTE)weapon.type);
    Integer(weapon.ammo);

    Command(0x0249);
    Word((short)model);
  }

  void SetHealth(int health) {
    Command(0x0223);
    Variable(CharacterVariable);
    Integer(health);
  }

  void AddArmour(int armour) {
    Command(0x035F);
    Variable(CharacterVariable);
    Integer(armour);
  }

  void AddMoney(int money) {
    Command(0x0109);
    Variable(PlayerVariable);
    Integer(money);
  }

  void LoadScene(const Position& position) {
    Command(0x03CB);
    Coordinates(position);
  }

  void StartMission(int mission) {
    Command(0x0417);
    Word((short)mission);
  }

  void Run() {
    static BYTE commands[Capacity];

    Command(0x004E);
    memcpy(commands, buffer, length);

    typedef void*(__cdecl * StartScript)(const BYTE* firstCommand);
    ((StartScript)0x464C20)(commands);
  }

 private:
  static const size_t Capacity = 512;
  static const WORD PlayerVariable = 0x08;
  static const WORD CharacterVariable = 0x0C;
  BYTE buffer[Capacity];
  size_t length;

  void Append(const void* data, size_t size) {
    memcpy(buffer + length, data, size);
    length += size;
  }

  void Typed(BYTE type, const void* data, size_t size) {
    Append(&type, sizeof type);
    Append(data, size);
  }

  void Command(WORD number) { Append(&number, sizeof number); }
  void Variable(WORD offset) { Typed(2, &offset, sizeof offset); }
  void Byte(BYTE value) { Typed(4, &value, sizeof value); }
  void Word(short value) { Typed(5, &value, sizeof value); }
  void Integer(int value) { Typed(1, &value, sizeof value); }
  void Float(float value) { Typed(6, &value, sizeof value); }

  void Coordinates(const Position& position) {
    Float(position.x);
    Float(position.y);
    Float(position.z);
  }
};

struct MissionStart {
  int mission;
  bool isScreenBlack;
  Position position;
  std::vector<HeldWeapon> weapons;
  int health;
  int addedArmour;
  int addedMoney;
};

inline void StartMissionAgain(const MissionStart& start) {
  const short fadeTime = 500, waitTime = 700;
  const float standingHeight = 1.0f;

  Position feet = start.position;
  feet.z -= standingHeight;

  GameScript script;
  script.SetMissionFlag();
  script.TakeControlAway();
  script.FadeToBlack(fadeTime);
  script.Wait(waitTime);
  script.ClearWantedLevel();

  if (IsInVehicle())
    script.LeaveVehicleAndPlacePlayer(feet);
  else
    script.PlacePlayer(feet);

  script.StopPlayerActions();
  for (const HeldWeapon& weapon : start.weapons) script.GiveWeapon(weapon);
  script.SetHealth(start.health);
  if (start.addedArmour > 0) script.AddArmour(start.addedArmour);
  if (start.addedMoney > 0) script.AddMoney(start.addedMoney);

  script.LoadScene(start.position);

  if (!start.isScreenBlack) {
    script.ShowScreen(fadeTime);
    script.Wait(waitTime);
  }

  script.StartMission(start.mission);

  script.Run();
}
}
