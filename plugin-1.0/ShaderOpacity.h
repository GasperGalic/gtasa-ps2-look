#pragma once
#include <d3d9.h>
#include <string.h>

#include <vector>

typedef std::vector<DWORD> ShaderCode;

const DWORD ParameterMark = 1u << 31;

inline DWORD ShaderRegister(DWORD type, DWORD number) {
  return ParameterMark | (type << D3DSP_REGTYPE_SHIFT & D3DSP_REGTYPE_MASK) |
         (type << D3DSP_REGTYPE_SHIFT2 & D3DSP_REGTYPE_MASK2) | number;
}

inline DWORD ShaderInstruction(DWORD operation, DWORD parameters) {
  return operation | parameters << D3DSI_INSTLENGTH_SHIFT;
}

inline DWORD FloatBits(float value) {
  DWORD bits;
  memcpy(&bits, &value, sizeof bits);
  return bits;
}

inline DWORD LastConstant() { return ShaderRegister(D3DSPR_CONST, 31); }

inline bool UsesRegister(DWORD token, DWORD shaderRegister) {
  const DWORD registerBits = ParameterMark | D3DSP_REGTYPE_MASK |
                             D3DSP_REGTYPE_MASK2 | D3DSP_REGNUM_MASK;
  return (token & registerBits) == shaderRegister;
}

inline bool IsPlainTemporary(DWORD source) {
  return (source & ~(DWORD)D3DSP_REGNUM_MASK) ==
         (ShaderRegister(D3DSPR_TEMP, 0) | D3DSP_NOSWIZZLE);
}

inline size_t InstructionLength(DWORD token) {
  const bool isComment = (token & D3DSI_OPCODE_MASK) == D3DSIO_COMMENT;
  if (isComment)
    return 1 + ((token & D3DSI_COMMENTSIZE_MASK) >> D3DSI_COMMENTSIZE_SHIFT);

  return 1 + ((token & D3DSI_INSTLENGTH_MASK) >> D3DSI_INSTLENGTH_SHIFT);
}

inline size_t FindOutput(const ShaderCode& shader) {
  const DWORD move = ShaderInstruction(D3DSIO_MOV, 2);
  const DWORD output = ShaderRegister(D3DSPR_COLOROUT, 0);

  for (size_t i = 1; i < shader.size() && shader[i] != D3DPS_END();
       i += InstructionLength(shader[i])) {
    if (shader[i] == move && i + 2 < shader.size() &&
        UsesRegister(shader[i + 1], output))
      return i;
  }

  return 0;
}

inline ShaderCode WithStrongerOpacity(const ShaderCode& shader, float factor) {
  if (shader.empty() || shader[0] != D3DPS_VERSION(2, 0)) return {};

  const size_t output = FindOutput(shader);
  if (!output || !IsPlainTemporary(shader[output + 2])) return {};

  for (DWORD token : shader) {
    if (UsesRegister(token, LastConstant())) return {};
  }

  const DWORD colour = ShaderRegister(
      D3DSPR_TEMP, shader[output + 2] & (DWORD)D3DSP_REGNUM_MASK);
  const DWORD define = ShaderInstruction(D3DSIO_DEF, 5);
  const DWORD multiply = ShaderInstruction(D3DSIO_MUL, 3);

  ShaderCode result(shader);
  result.insert(result.begin() + output,
                {multiply, colour | D3DSP_WRITEMASK_3,
                 colour | D3DSP_REPLICATEALPHA, LastConstant()});
  result.insert(result.begin() + 1,
                {define, LastConstant() | D3DSP_WRITEMASK_ALL,
                 FloatBits(factor), 0, 0, 0});

  return result;
}
