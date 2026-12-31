#include <stdio.h>

#include "BorrowedCode.logic.h"

static const CodeBytes Original = {0x40, 0x25, 0xFF, 0xFF, 0x00, 0x00};
static const CodeBytes Changed = {0xE8, 0x12, 0x34, 0x56, 0x78, 0x90};
static const CodeBytes OtherChange = {0xE9, 0x12, 0x34, 0x56, 0x78, 0x90};

static bool Expect(bool isTrue, const char* promise) {
  if (!isTrue) printf("Not true: %s.\n", promise);
  return isTrue;
}

static bool TestChangeComesBack() {
  BorrowedCode code(Original);
  const bool isRestored = code.ShouldRestore(Changed);
  const bool isGivenBack = code.ShouldGiveBack(Original);

  return Expect(isRestored && code.Original() == Original,
                "Fusion Fix finds the original code") &
         Expect(isGivenBack && code.Changed() == Changed,
                "the change of Renewed120 comes back") &
         Expect(!code.ShouldGiveBack(Original), "it comes back only one time");
}

static bool TestGameWithoutTheChange() {
  BorrowedCode code(Original);

  return Expect(!code.ShouldRestore(Original) && !code.ShouldGiveBack(Original),
                "a game without Renewed120 stays the same");
}

static bool TestUnknownChange() {
  BorrowedCode code(Original);

  return Expect(!code.ShouldRestore(OtherChange), "an unknown change stays");
}

static bool TestLaterChange() {
  BorrowedCode code(Original);
  code.ShouldRestore(Changed);

  return Expect(!code.ShouldGiveBack(OtherChange),
                "a later change of another mod stays");
}

int main() {
  const bool passed = TestChangeComesBack() & TestGameWithoutTheChange() &
                      TestUnknownChange() & TestLaterChange();
  if (!passed) return 1;

  printf("Borrowed code: Fusion Fix and Renewed120 each get their code\n");
  return 0;
}
