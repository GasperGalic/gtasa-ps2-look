#include <stdio.h>
#include <string.h>

#include "CleanLeaves.logic.h"

static bool Expect(bool isTrue, const char* promise) {
  if (!isTrue) printf("Not true: %s.\n", promise);
  return isTrue;
}

static bool TestPasses() {
  const DrawStates solid = {true, true, true, OpacityTest::AtLeastLimit};
  const DrawStates edge = {true, true, false, OpacityTest::BelowLimit};
  const DrawStates onePass = {true, true, true, OpacityTest::Other};
  const DrawStates light = {true, false, true, OpacityTest::AtLeastLimit};
  const DrawStates untested = {false, true, true, OpacityTest::AtLeastLimit};

  return Expect(FindLeafPass(solid) == LeafPass::Solid &&
                    FindLeafPass(edge) == LeafPass::Edge,
                "the plugin finds both passes of SkyGfx") &&
         Expect(FindLeafPass(onePass) == LeafPass::None &&
                    FindLeafPass(light) == LeafPass::None &&
                    FindLeafPass(untested) == LeafPass::None,
                "all other drawing stays as it is");
}

static bool IsPalmOrBush(const char* name) {
  const char* const parts[] = {"palm", "bush", "proc", "desert", "nitree"};
  const char* const mixedFiles[] = {"gtatreeshi", "gta_tree_bevhills"};

  for (const char* part : parts) {
    if (strstr(name, part)) return true;
  }

  for (const char* file : mixedFiles) {
    if (!strcmp(name, file)) return true;
  }

  return false;
}

static bool TestPalmsAndBushes() {
  for (const char* file : LeafTextureFiles) {
    if (!Expect(!IsPalmOrBush(file), "palms and bushes stay as they are"))
      return false;
  }

  for (const char* model : LeafModels) {
    if (!Expect(!IsPalmOrBush(model), "palms and bushes stay as they are"))
      return false;
  }

  return true;
}

int main() {
  if (!TestPasses() || !TestPalmsAndBushes()) return 1;

  printf("Clean leaves: only the edges of trees change\n");
  return 0;
}
