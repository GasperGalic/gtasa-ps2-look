#include <stdio.h>

#include "CleanLeaves.logic.h"
#include "ShaderOpacity.h"

const DWORD Move = ShaderInstruction(D3DSIO_MOV, 2);
const DWORD Multiply = ShaderInstruction(D3DSIO_MUL, 3);
const DWORD Colour = ShaderRegister(D3DSPR_TEMP, 3) | D3DSP_NOSWIZZLE;
const DWORD ColourTarget = ShaderRegister(D3DSPR_TEMP, 3) | D3DSP_WRITEMASK_ALL;
const DWORD Output = ShaderRegister(D3DSPR_COLOROUT, 0) | D3DSP_WRITEMASK_ALL;
const DWORD Constant = ShaderRegister(D3DSPR_CONST, 0) | D3DSP_NOSWIZZLE;
const DWORD Coordinates = ShaderRegister(D3DSPR_TEXTURE, 0) | D3DSP_NOSWIZZLE;

static bool Expect(bool isTrue, const char* promise) {
  if (!isTrue) printf("Not true: %s.\n", promise);
  return isTrue;
}

static ShaderCode SkyGfxShader(DWORD colour, DWORD constant) {
  return {D3DPS_VERSION(2, 0),
          D3DSHADER_COMMENT(2),
          Output,
          Move,
          Multiply,
          ColourTarget,
          Colour,
          constant,
          Move,
          Output,
          colour,
          D3DPS_END()};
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

static bool TestTreeTypes() {
  const int tree = 1 << 11, palm = 2 << 11, glass = 4 << 11;
  const int allOtherFlags = ~(15 << 11);

  return Expect(IsTreeType(tree) && IsTreeType(palm | allOtherFlags),
                "trees and palms are leaves") &&
         Expect(!IsTreeType(glass) && !IsTreeType(allOtherFlags),
                "glass and models without a type are not leaves");
}

static bool TestStrongerOpacity() {
  const DWORD colour = ShaderRegister(D3DSPR_TEMP, 3);
  const ShaderCode expected = {D3DPS_VERSION(2, 0),
                               ShaderInstruction(D3DSIO_DEF, 5),
                               LastConstant() | D3DSP_WRITEMASK_ALL,
                               FloatBits(1.5f),
                               0,
                               0,
                               0,
                               D3DSHADER_COMMENT(2),
                               Output,
                               Move,
                               Multiply,
                               ColourTarget,
                               Colour,
                               Constant,
                               Multiply,
                               colour | D3DSP_WRITEMASK_3,
                               colour | D3DSP_REPLICATEALPHA,
                               LastConstant(),
                               Move,
                               Output,
                               Colour,
                               D3DPS_END()};

  return Expect(
      WithStrongerOpacity(SkyGfxShader(Colour, Constant), 1.5f) == expected,
      "only the opacity becomes stronger");
}

static bool TestUnknownShaders() {
  ShaderCode otherVersion = SkyGfxShader(Colour, Constant);
  otherVersion[0] = D3DPS_VERSION(3, 0);
  ShaderCode cut = SkyGfxShader(Colour, Constant);
  cut.resize(10);

  const ShaderCode unknown[] = {
      {},
      otherVersion,
      cut,
      SkyGfxShader(Coordinates, Constant),
      SkyGfxShader(Colour, LastConstant() | D3DSP_NOSWIZZLE)};

  for (const ShaderCode& shader : unknown) {
    if (!Expect(WithStrongerOpacity(shader, 1.5f).empty(),
                "a shader that the plugin does not know stays"))
      return false;
  }

  return true;
}

int main() {
  if (!TestPasses() || !TestTreeTypes() || !TestStrongerOpacity() ||
      !TestUnknownShaders())
    return 1;

  printf("Clean leaves: only tree edges change, unknown shaders stay\n");
  return 0;
}
