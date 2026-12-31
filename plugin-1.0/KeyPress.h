#pragma once
#include "GameFocus.h"

class KeyPress {
 public:
  explicit KeyPress(int key) : key(key), wasDown(false) {}
  void ChangeKey(int newKey) { key = newKey; }

  bool WasJustPressed() {
    bool isDown = IsGameFocused() && (GetAsyncKeyState(key) & 0x8000);
    bool justPressed = isDown && !wasDown;
    wasDown = isDown;
    return justPressed;
  }

 private:
  int key;
  bool wasDown;
};
