#include <map>
#include <set>

#include "CleanLeaves.logic.h"
#include "ShaderOpacity.h"
#include "game/DrawStates.h"
#include "game/Models.h"
#include "game/SkyGfx.h"

using namespace SanAndreas10;

typedef IDirect3DPixelShader9 Shader;

static bool isLeafNow = false;
static IDirect3DDevice9* knownDevice = nullptr;
static std::map<Shader*, Shader*> steeperShaders;
static Shader* originalShader = nullptr;
static Shader* steeperShader = nullptr;

static std::set<int> FindLeafTextureFiles() {
  std::set<int> files;

  for (const char* name : LeafTextureFiles) {
    files.insert(FindTextureFile(name));
  }

  files.erase(-1);
  return files;
}

static std::set<ModelName> FindLeafModels() {
  std::set<ModelName> models;

  for (const char* name : LeafModels) {
    models.insert(FindModelName(name));
  }

  return models;
}

static bool IsLeafModel(DWORD model) {
  static const std::set<int> files = FindLeafTextureFiles();
  static const std::set<ModelName> models = FindLeafModels();

  return files.count(TextureFileOfModel(model)) ||
         models.count(NameOfModel(model));
}

static bool IsSolidLeafModel(Entity* entity) {
  static const bool isTested = IsTestedSkyGfx();
  if (!isTested) return false;

  const DWORD model = ModelOf(entity);
  return model && OpacityOfModel(model) == FullOpacity && IsLeafModel(model);
}

static void __fastcall RenderEntity(Entity* entity) {
  const bool wasLeaf = isLeafNow;

  isLeafNow = IsSolidLeafModel(entity);
  OriginalRenderEntity(entity);
  isLeafNow = wasLeaf;
}

static void ForgetOldDevice() {
  if (knownDevice == DrawingDevice()) return;

  for (const auto& known : steeperShaders) {
    known.first->Release();
    if (known.second) known.second->Release();
  }

  steeperShaders.clear();
  knownDevice = DrawingDevice();
}

static ShaderCode ReadShader(Shader* shader) {
  UINT size = 0;
  if (FAILED(shader->GetFunction(nullptr, &size))) return {};

  ShaderCode code(size / sizeof(DWORD));
  if (FAILED(shader->GetFunction(code.data(), &size))) return {};

  return code;
}

static Shader* CreateSteeperShader(Shader* original) {
  const ShaderCode code =
      WithStrongerOpacity(ReadShader(original), (float)FullOpacity / LeafLimit);
  Shader* steeper = nullptr;

  if (code.empty() ||
      FAILED(DrawingDevice()->CreatePixelShader(code.data(), &steeper)))
    return nullptr;

  return steeper;
}

static Shader* SteeperShader(Shader* original) {
  const auto found = steeperShaders.find(original);
  if (found != steeperShaders.end()) return found->second;

  original->AddRef();
  return steeperShaders[original] = CreateSteeperShader(original);
}

static Shader* CurrentShader() {
  Shader* shader = nullptr;
  if (FAILED(DrawingDevice()->GetPixelShader(&shader)) || !shader)
    return nullptr;

  shader->Release();
  return shader;
}

static bool ChooseSteeperShader() {
  ForgetOldDevice();

  Shader* const current = CurrentShader();
  Shader* const steeper = current ? SteeperShader(current) : nullptr;
  if (!steeper) return false;

  originalShader = current;
  steeperShader = steeper;
  return true;
}

static void RestoreShader() {
  if (!steeperShader) return;

  if (CurrentShader() == steeperShader)
    DrawingDevice()->SetPixelShader(originalShader);

  steeperShader = nullptr;
}

static void DrawSolidLeaves() {
  const DWORD limit = DrawState(D3DRS_ALPHAREF);

  SetDrawState(D3DRS_ALPHABLENDENABLE, FALSE);
  SetDrawState(D3DRS_ALPHAREF, LeafLimit);
  OriginalFlushStates();

  SetDrawState(D3DRS_ALPHABLENDENABLE, TRUE);
  SetDrawState(D3DRS_ALPHAREF, limit);
}

static void DrawLeafEdges() {
  const DWORD limit = DrawState(D3DRS_ALPHAREF);
  SetDrawState(D3DRS_ALPHAFUNC, D3DCMP_LESSEQUAL);
  SetDrawState(D3DRS_ALPHAREF, FullOpacity);
  OriginalFlushStates();
  DrawingDevice()->SetPixelShader(steeperShader);

  SetDrawState(D3DRS_ALPHAFUNC, D3DCMP_LESS);
  SetDrawState(D3DRS_ALPHAREF, limit);
}

static OpacityTest CurrentTest() {
  switch (DrawState(D3DRS_ALPHAFUNC)) {
    case D3DCMP_GREATEREQUAL:
      return OpacityTest::AtLeastLimit;
    case D3DCMP_LESS:
      return OpacityTest::BelowLimit;
  }

  return OpacityTest::Other;
}

static LeafPass CurrentPass() {
  if (!isLeafNow) return LeafPass::None;

  const bool isTested = DrawState(D3DRS_ALPHATESTENABLE) != FALSE;
  const bool writesDepth = DrawState(D3DRS_ZWRITEENABLE) != FALSE;
  const bool hasUsualBlend = DrawState(D3DRS_ALPHABLENDENABLE) &&
                             DrawState(D3DRS_SRCBLEND) == D3DBLEND_SRCALPHA &&
                             DrawState(D3DRS_DESTBLEND) == D3DBLEND_INVSRCALPHA;

  return FindLeafPass({isTested, hasUsualBlend, writesDepth, CurrentTest()});
}

static void __cdecl FlushStates() {
  RestoreShader();

  const LeafPass pass = CurrentPass();
  if (pass == LeafPass::None || !ChooseSteeperShader())
    return OriginalFlushStates();

  if (pass == LeafPass::Solid) return DrawSolidLeaves();
  DrawLeafEdges();
}

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
  if (reason == DLL_PROCESS_ATTACH && IsRunning() &&
      RedirectFunction(RenderEntityFunction, RenderEntityStart, &RenderEntity))
    RedirectFunction(FlushStatesFunction, FlushStatesStart, &FlushStates);

  return TRUE;
}
