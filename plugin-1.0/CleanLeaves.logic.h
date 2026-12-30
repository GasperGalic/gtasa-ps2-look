#pragma once

const int LeafLimit = 200;
const int FullOpacity = 255;

const char* const LeafTextureFiles[] = {"gta_tree_boak",
                                        "gta_tree_palm",
                                        "gta_tree_pine",
                                        "gta_tree_oldpine",
                                        "gta_tree_bevhills",
                                        "gta_deserttrees",
                                        "gta_brokentrees",
                                        "gta_proc_bush",
                                        "tree1",
                                        "tree2",
                                        "tree3",
                                        "vgsn_nitree"};
const char* const LeafModels[] = {"sm_bush_large_1", "sm_bush_small_1"};

enum class LeafPass { None, Solid, Edge };
enum class OpacityTest { Other, AtLeastLimit, BelowLimit };

struct DrawStates {
  bool isTested, hasUsualBlend, writesDepth;
  OpacityTest test;
};

inline bool IsTreeType(int modelFlags) {
  const int tree = 1, palm = 2;
  const int specialType = modelFlags >> 11 & 15;

  return specialType == tree || specialType == palm;
}

inline LeafPass FindLeafPass(const DrawStates& draw) {
  if (!draw.isTested || !draw.hasUsualBlend) return LeafPass::None;

  if (draw.writesDepth && draw.test == OpacityTest::AtLeastLimit)
    return LeafPass::Solid;
  if (!draw.writesDepth && draw.test == OpacityTest::BelowLimit)
    return LeafPass::Edge;

  return LeafPass::None;
}
