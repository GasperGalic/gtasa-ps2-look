#pragma once
#include <array>

typedef std::array<unsigned char, 6> CodeBytes;

class BorrowedCode {
 public:
  explicit BorrowedCode(const CodeBytes& original)
      : original(original), changed(original), isBorrowed(false) {}

  bool ShouldRestore(const CodeBytes& current) {
    const unsigned char call = 0xE8, nothing = 0x90;
    if (current.front() != call || current.back() != nothing) return false;

    changed = current;
    isBorrowed = true;
    return true;
  }

  bool ShouldGiveBack(const CodeBytes& current) {
    const bool canGiveBack = isBorrowed && current == original;
    isBorrowed = false;
    return canGiveBack;
  }

  const CodeBytes& Original() const { return original; }
  const CodeBytes& Changed() const { return changed; }

 private:
  const CodeBytes original;
  CodeBytes changed;
  bool isBorrowed;
};
