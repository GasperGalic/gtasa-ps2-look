#include <string.h>

#include "LetterCopy.logic.h"
#include "game/Letters.h"

using namespace SanAndreas10;

const int LettersOnPlate = 8;
const int LongestName = 10;

static LetterSheet ReadSheet(const SheetInGame& place) {
  Raster* raster = SheetRaster(place);
  if (!raster || RasterDepth(raster) != 32) return {};

  return {SheetPixels(place), RasterWidth(raster), RasterHeight(raster),
          RasterBytesInRow(raster)};
}

static std::vector<LetterCell> FindCells(DWORD function, const char* text,
                                         int count) {
  std::vector<LetterCell> cells;

  for (int i = 0; i < count; i++) {
    LetterCell cell = {1, 1};
    FindLetterCell(function, text[i], &cell.column, &cell.row);
    cells.push_back(cell);
  }

  return cells;
}

static bool WriteLevel(Raster* raster, int level, const Picture& picture) {
  BYTE* pixels = LockForWriting(raster, level);
  if (!pixels) return false;

  const int bytesInRow = RasterBytesInRow(raster);
  for (int y = 0; y < picture.height; y++) {
    memcpy(pixels + y * bytesInRow, &picture.pixels[y * picture.width],
           picture.width * sizeof(Pixel));
  }

  Unlock(raster);
  return true;
}

static bool WriteAllLevels(Raster* raster, Picture picture) {
  const int levels = RasterLevels(raster);

  for (int level = 0; level < levels; level++) {
    if (!WriteLevel(raster, level, picture)) return false;
    picture = HalfSize(picture);
  }

  return levels > 0;
}

static Raster* CreateSignRaster(const Picture& picture, int copies) {
  Raster* raster = CreateRaster(picture.width, picture.height,
                                TextureWithOpacity | SmallerCopies);
  if (!raster || LimitCopies(raster, copies)) return raster;

  DestroyRaster(raster);
  return nullptr;
}

static Raster* CreatePlateRaster(const Picture& picture) {
  return CreateRaster(picture.width, picture.height,
                      TextureWithoutOpacity | SmallerCopies);
}

static Texture* CreateLetterTexture(Raster* raster, const Picture& picture,
                                    const char* text) {
  if (!raster) return nullptr;

  Texture* texture =
      WriteAllLevels(raster, picture) ? CreateTexture(raster) : nullptr;
  if (!texture) {
    DestroyRaster(raster);
    return nullptr;
  }

  char name[LongestName + 1] = {};
  strncpy(name, text, LongestName);
  SetTextureName(texture, name);
  SmoothAtAllDistances(texture);

  return texture;
}

static Texture* __cdecl CreateSignTexture(const char* text, int count) {
  const LetterSheet sheet = ReadSheet(SignSheet);
  if (!IsSharp(sheet)) return OriginalSignTexture(text, count);

  const Picture picture =
      JoinLetters(sheet, FindCells(SignLetterCell, text, count));
  Raster* raster = CreateSignRaster(picture, CopiesDownToOriginal(sheet));
  return CreateLetterTexture(raster, picture, text);
}

static Texture* __cdecl CreatePlateTexture(const char* text, int city) {
  const LetterSheet sheet = ReadSheet(PlateSheet);
  if (!IsSharp(sheet)) return OriginalPlateTexture(text, city);

  const Picture picture =
      JoinLetters(sheet, FindCells(PlateLetterCell, text, LettersOnPlate));
  return CreateLetterTexture(CreatePlateRaster(picture), picture, text);
}

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
  if (reason == DLL_PROCESS_ATTACH && IsRunning()) {
    RedirectFunction(SignTextureFunction, SignTextureStart, &CreateSignTexture);
    RedirectFunction(PlateTextureFunction, PlateTextureStart,
                     &CreatePlateTexture);
  }
  return TRUE;
}
