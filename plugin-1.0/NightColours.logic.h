#pragma once

const unsigned long MaterialEffects = 0x120;

struct ModelPart {
  bool isBuildingForGame;
  unsigned long pipelineOwner;
  bool hasDayColours, hasNightColours;
};

inline bool IsBuilding(const ModelPart& part) {
  if (part.isBuildingForGame) return true;

  return part.pipelineOwner == MaterialEffects && part.hasDayColours &&
         part.hasNightColours;
}
