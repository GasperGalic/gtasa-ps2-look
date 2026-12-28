#include <math.h>
#include <string.h>
#include <windows.h>

#include "hudrefs.h"

static const DWORD kTimestamp = 0x5D66AE66;
static int& ScreenW = *(int*)0xCA2DB0;
static int& ScreenH = *(int*)0xCA2DB4;
static float& DrawFov = *(float*)0x94BC04;
static float& Aspect = *(float*)0xCCDF30;
static DWORD& StreamMemory = *(DWORD*)0x913074;

static double g_hudWidth = 640.0;
static double g_wide = 1.0;
static float g_fov = 70.0f;
static float g_fovSprite = 70.0f;
static float g_detail = 1.0f;
static bool g_view, g_hud;
static DWORD g_streamBytes;

static float RealAspect() {
  if (ScreenW <= 0 || ScreenH <= 0) return 4.0f / 3.0f;
  return (float)ScreenW / (float)ScreenH;
}

static void __cdecl SetFov(float fov) {
  double wide = RealAspect() / (4.0 / 3.0);
  if (wide < 1.0) wide = 1.0;

  g_hudWidth = g_hud ? 640.0 * wide : 640.0;
  g_wide = g_view ? wide : 1.0;

  if (g_streamBytes && StreamMemory < g_streamBytes)
    StreamMemory = g_streamBytes;

  g_fov = fov;
  g_fovSprite = (float)(fov * g_wide);

  if (g_wide > 1.0) {
    const double rad = 3.14159265358979323846 / 180.0;
    fov = (float)(2.0 * atan(tan(fov * 0.5 * rad) * g_wide) / rad);
  }

  DrawFov = fov;
}

static __declspec(naked) void TanWide() {
  __asm {
        mov  eax, 0x856810
        call eax
        fmul g_wide
        ret
  }
}

static float Sq(float v) { return v * v; }

static void __cdecl SetVisibilityCamera(BYTE* camera) {
  const float lod = *(float*)0xBFB538, gen = *(float*)0xBFB53C;
  float hi = 45.0f * gen * g_detail, normal = 70.0f * lod * g_detail;
  const float fade = 150.0f * lod;

  if (normal > fade) normal = fade;
  if (hi > normal && g_detail > 1.0f) hi = normal;

  *(BYTE**)0xD13054 = camera;
  *(BYTE**)0xD13058 = *(BYTE**)(camera + 4) + 0x40;

  *(float*)0xD13034 = Sq(20.0f * lod * g_detail);
  *(float*)0xD13030 = Sq(50.0f * lod * g_detail);
  *(float*)0xD1304C = Sq(hi);
  *(float*)0xD13048 = Sq(normal);
  *(float*)0xD13044 = Sq(fade);
  *(float*)0xD13040 = Sq(fade);
  *(float*)0xD1303C = Sq(60.0f * lod);
  *(float*)0xD13038 = Sq(70.0f * lod);
}

static float __cdecl CalcAspect() {
  Aspect = RealAspect();
  return Aspect;
}

static __declspec(naked) void DrawMoon() {
  __asm {
        mov  eax, [esp + 14h]
        mov  [esp + 10h], eax
        mov  eax, 0x7533F0
        jmp  eax
  }
}

struct Rect {
  float left, bottom, right, top;
};

static float SideBar() {
  float bar = (ScreenW - ScreenH * (4.0f / 3.0f)) * 0.5f;
  return bar > 0.0f ? bar : 0.0f;
}

typedef void(__thiscall* DrawSprite_t)(void* sprite, const Rect* rect,
                                       const void* color);
typedef void(__cdecl* DrawRect_t)(const Rect* rect, const void* color);

static void __fastcall DrawSplashOver(void* sprite, void*, const Rect* full,
                                      const void* color) {
  Rect r = *full;
  const float bar = SideBar();

  if (bar > 0.0f) {
    r.left = bar;
    r.right = ScreenW - bar;
  }

  ((DrawSprite_t)0x7576D0)(sprite, &r, color);
}

static void __fastcall DrawSplash(void* sprite, void* edx, const Rect* full,
                                  const void* color) {
  static const BYTE black[4] = {0, 0, 0, 255};
  if (g_hud) g_hudWidth = 640.0 * max(1.0, RealAspect() / (4.0 / 3.0));
  if (SideBar() > 0.0f) ((DrawRect_t)0x756E80)(full, black);
  DrawSplashOver(sprite, edx, full, color);
}

static float __cdecl ShiftedBar(float x) { return x + SideBar(); }
static __declspec(naked) void DrawLoadingBar() {
  __asm {
        push dword ptr [esp + 4]
        call ShiftedBar
        add  esp, 4
        fstp dword ptr [esp + 4]
        mov  eax, 0x7579F0
        jmp  eax
  }
}

static bool Write(DWORD at, const void* data, SIZE_T n) {
  DWORD old;
  if (!VirtualProtect((void*)at, n, PAGE_EXECUTE_READWRITE, &old)) return false;

  memcpy((void*)at, data, n);

  VirtualProtect((void*)at, n, old, &old);
  FlushInstructionCache(GetCurrentProcess(), (void*)at, n);

  return true;
}

static void Jump(DWORD at, void* to, BYTE op = 0xE9) {
  BYTE code[5] = {op};
  *(DWORD*)(code + 1) = (DWORD)to - at - 5;

  Write(at, code, 5);
}

static const DWORD kTanCalls[] = {0x516F10, 0x521386, 0x52EC90, 0x52080F,
                                  0x527316, 0x527361, 0x561597, 0x5615F6};
static const struct {
  DWORD at;
  float* use;
} kFovReads[] = {
    {0x53A578, &g_fov},       {0x73B411, &g_fovSprite}, {0x73B42B, &g_fov},
    {0x7532DB, &g_fovSprite}, {0x7532F5, &g_fov},
};

static const struct {
  DWORD at, target;
  void* to;
} kMoonCall = {0x72B744, 0x7533F0, DrawMoon};
static const struct {
  DWORD at, target;
  void* to;
} kSplashCalls[] = {
    {0x59C323, 0x7576D0, DrawSplash},
    {0x59C341, 0x7576D0, DrawSplash},
    {0x59C378, 0x7576D0, DrawSplashOver},
    {0x59C77B, 0x7579F0, DrawLoadingBar},
};

static bool Calls(DWORD at, DWORD target) {
  return *(BYTE*)at == 0xE8 && at + 5 + *(DWORD*)(at + 1) == target;
}

static bool IsKnownBuild() {
  BYTE* base = (BYTE*)GetModuleHandleA(NULL);
  if ((DWORD)base != 0x400000) return false;

  IMAGE_NT_HEADERS* nt =
      (IMAGE_NT_HEADERS*)(base + ((IMAGE_DOS_HEADER*)base)->e_lfanew);
  if (nt->FileHeader.TimeDateStamp != kTimestamp) return false;

  static const BYTE setFov[] = {0x55, 0x8B, 0xEC, 0xD9, 0x45, 0x08, 0xD9,
                                0x1D, 0x04, 0xBC, 0x94, 0x00, 0x5D, 0xC3};
  static const BYTE aspect[] = {0x80, 0x3D, 0x83, 0x29, 0xC3, 0x00, 0x00};

  if (memcmp((void*)0x733AA0, setFov, sizeof setFov) ||
      memcmp((void*)0x733AB0, aspect, sizeof aspect))
    return false;

  for (int i = 0; i < sizeof kHudRefs / sizeof *kHudRefs; i++)
    if (*(DWORD*)kHudRefs[i] != 0x8A1A88) return false;

  for (int i = 0; i < sizeof kTanCalls / sizeof *kTanCalls; i++)
    if (!Calls(kTanCalls[i], 0x856810)) return false;

  if (!Calls(kMoonCall.at, kMoonCall.target)) return false;

  for (int i = 0; i < sizeof kSplashCalls / sizeof *kSplashCalls; i++)
    if (!Calls(kSplashCalls[i].at, kSplashCalls[i].target)) return false;

  for (int i = 0; i < sizeof kFovReads / sizeof *kFovReads; i++)
    if (*(DWORD*)kFovReads[i].at != 0x94BC04) return false;

  static const BYTE visCam[] = {0x55, 0x8B, 0xEC, 0xD9, 0x05,
                                0x38, 0xB5, 0xBF, 0x00};
  if (memcmp((void*)0x7667A0, visCam, sizeof visCam)) return false;

  return true;
}

BOOL WINAPI DllMain(HINSTANCE self, DWORD reason, LPVOID) {
  if (reason != DLL_PROCESS_ATTACH) return TRUE;
  DisableThreadLibraryCalls(self);
  if (!IsKnownBuild()) return TRUE;

  char ini[MAX_PATH];

  DWORD n = GetModuleFileNameA(self, ini, MAX_PATH);
  if (n < 4 || n >= MAX_PATH) return TRUE;
  strcpy(ini + n - 4, ".ini");

  g_view = GetPrivateProfileIntA("ClassicWide", "FixView", 1, ini) != 0;
  g_hud = GetPrivateProfileIntA("ClassicWide", "FixHud", 1, ini) != 0;

  int mb = GetPrivateProfileIntA("ClassicWide", "StreamingMemoryMB", 256, ini);
  if (mb > 512) mb = 512;
  g_streamBytes = mb > 50 ? (DWORD)mb << 20 : 0;

  if (g_hud) {
    const DWORD p = (DWORD)&g_hudWidth;
    for (int i = 0; i < sizeof kHudRefs / sizeof *kHudRefs; i++)
      Write(kHudRefs[i], &p, 4);
  }

  int detail =
      GetPrivateProfileIntA("ClassicWide", "VehicleDetailPercent", 200, ini);
  if (detail < 100) detail = 100;
  if (detail > 300) detail = 300;
  g_detail = detail / 100.0f;

  if (g_view) {
    Jump(0x733AB0, CalcAspect);
    for (int i = 0; i < sizeof kTanCalls / sizeof *kTanCalls; i++)
      Jump(kTanCalls[i], TanWide, 0xE8);
    for (int i = 0; i < sizeof kFovReads / sizeof *kFovReads; i++)
      Write(kFovReads[i].at, &kFovReads[i].use, 4);
  }

  if (GetPrivateProfileIntA("ClassicWide", "RoundMoon", 1, ini))
    Jump(kMoonCall.at, kMoonCall.to, 0xE8);

  if (GetPrivateProfileIntA("ClassicWide", "FixLoadingScreens", 1, ini))
    for (int i = 0; i < sizeof kSplashCalls / sizeof *kSplashCalls; i++)
      Jump(kSplashCalls[i].at, kSplashCalls[i].to, 0xE8);

  if (g_detail > 1.0f) Jump(0x7667A0, SetVisibilityCamera);
  Jump(0x733AA0, SetFov);

  return TRUE;
}
