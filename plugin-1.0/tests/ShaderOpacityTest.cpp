#include <stdio.h>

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
  if (!TestStrongerOpacity() || !TestUnknownShaders()) return 1;

  printf("Shader opacity: only the opacity changes, unknown shaders stay\n");
  return 0;
}
