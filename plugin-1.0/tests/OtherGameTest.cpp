#include <stdio.h>
#include <string.h>

#include <vector>

#include "game/StandIn.h"

using namespace SanAndreas10;

static const char* BrokenPromise(const char* plugin) {
  static const std::vector<BYTE> original(gameMemory,
                                          gameMemory + sizeof gameMemory);
  char name[MAX_PATH], path[MAX_PATH];

  sprintf_s(name, "%s.asi", plugin);
  GetFullPathNameA(name, MAX_PATH, path, nullptr);

  for (DWORD timestamp : {OtherTimestamp, ExeTimestamp}) {
    if (!SetTimestamp(timestamp)) return "the test can set the game version";
    HMODULE module = LoadLibraryA(path);

    if (!module) return "the plugin loads";
    bool hasChanged =
        memcmp(gameMemory, original.data(), sizeof gameMemory) != 0;
    FreeLibrary(module);

    memcpy(gameMemory, original.data(), sizeof gameMemory);
    if (timestamp == OtherTimestamp && hasChanged)
      return "change nothing in another game version";
    if (timestamp == ExeTimestamp && !hasChanged)
      return "work in version 1.0 US";
  }
  return nullptr;
}

int main(int count, char** plugins) {
  if (!PlaceGameCode()) {
    printf("The test memory does not cover the game addresses.\n");

    return 1;
  }

  for (int i = 1; i < count; i++) {
    const char* promise = BrokenPromise(plugins[i]);
    if (promise) {
      printf("%s breaks the promise: %s.\n", plugins[i], promise);
      return 1;
    }

    printf("%s: does nothing in another game version\n", plugins[i]);
  }
  return count > 1 ? 0 : 1;
}
