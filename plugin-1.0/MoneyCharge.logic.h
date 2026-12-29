#pragma once

class MoneyCharge {
 public:
  void MissionStarted(int money) {
    total = 0;
    lastMoney = money;
    wasFree = true;
  }

  void Update(bool isFree, int money) {
    bool isTreatedOrArrested = !isFree || !wasFree;
    if (isTreatedOrArrested && money < lastMoney) total += lastMoney - money;

    lastMoney = money;
    wasFree = isFree;
  }

  int Total() const { return total; }

 private:
  int total = 0;
  int lastMoney = 0;
  bool wasFree = true;
};
