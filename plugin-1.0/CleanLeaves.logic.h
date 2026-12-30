#pragma once

const int LeafLimit = 200;
const int FullOpacity = 255;

const char* const LeafTextureFiles[] = {
    "gta_tree_boak", "gta_tree_pine", "gta_tree_oldpine", "tree1",
    "tree2",         "tree3",         "gtatreesh",        "gtatreesh04",
    "gtatreeshi7",   "gtatreeshi9",   "gtatreeshifir",    "vegtresshi9b"};
const char* const LeafModels[] = {"sm_bevhiltreepv", "aw_streettree1",
                                  "aw_streettree2", "aw_streettree3"};

enum class LeafPass { None, Solid, Edge };
enum class OpacityTest { Other, AtLeastLimit, BelowLimit };

struct DrawStates {
  bool isTested, hasUsualBlend, writesDepth;
  OpacityTest test;
};

inline LeafPass FindLeafPass(const DrawStates& draw) {
  if (!draw.isTested || !draw.hasUsualBlend) return LeafPass::None;

  if (draw.writesDepth && draw.test == OpacityTest::AtLeastLimit)
    return LeafPass::Solid;
  if (!draw.writesDepth && draw.test == OpacityTest::BelowLimit)
    return LeafPass::Edge;

  return LeafPass::None;
}
