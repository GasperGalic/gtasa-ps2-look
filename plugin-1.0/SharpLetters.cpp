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

static Picture ReadCopy(Raster* raster, const LetterSheet& sheet, int copy,
                        const std::vector<LetterCell>& cells) {
  if (copy == 0) return JoinLetters(sheet, cells);

  D3DLOCKED_RECT locked;
  if (!LockCopy(raster, copy, D3DLOCK_READONLY, &locked)) return {};

  const LetterSheet smaller = {(const unsigned char*)locked.pBits,
                               sheet.width >> copy, sheet.height >> copy,
                               locked.Pitch};
  const Picture picture = JoinLetters(smaller, cells);

  UnlockCopy(raster, copy);
  return picture;
}

static bool WriteCopy(Raster* raster, int copy, const Picture& picture) {
  D3DLOCKED_RECT locked;
  if (picture.pixels.empty() || !LockCopy(raster, copy, 0, &locked))
    return false;

  for (int y = 0; y < picture.height; y++) {
    memcpy((BYTE*)locked.pBits + y * locked.Pitch,
           &picture.pixels[y * picture.width], picture.width * sizeof(Pixel));
  }

  UnlockCopy(raster, copy);
  return true;
}

static bool WriteAllCopies(Raster* target, Raster* source,
                           const LetterSheet& sheet,
                           const std::vector<LetterCell>& cells) {
  const int copies = CountCopies(target);

  for (int copy = 0; copy < copies; copy++) {
    const Picture picture = ReadCopy(source, sheet, copy, cells);
    if (!WriteCopy(target, copy, picture)) return false;
  }

  return true;
}

static Raster* CreateLetterRaster(const LetterSheet& sheet, int letters,
                                  const LetterFormat& format, int copies) {
  const int width = sheet.width / LettersInRow;
  Raster* raster = CreateRaster(width * letters, width * 2, format.raster);
  if (!raster || LimitCopies(raster, format.picture, copies)) return raster;

  DestroyRaster(raster);
  return nullptr;
}

static Texture* CreateLetterTexture(const SheetInGame& place,
                                    const LetterSheet& sheet,
                                    const std::vector<LetterCell>& cells,
                                    const LetterFormat& format,
                                    const char* text) {
  Raster* source = SheetRaster(place);
  Raster* raster = CreateLetterRaster(sheet, (int)cells.size(), format,
                                      CopiesDownToOriginal(sheet.width));
  if (!raster) return nullptr;

  Texture* texture = WriteAllCopies(raster, source, sheet, cells)
                         ? CreateTexture(raster)
                         : nullptr;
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

  return CreateLetterTexture(SignSheet, sheet,
                             FindCells(SignLetterCell, text, count),
                             WithOpacity, text);
}

static Texture* __cdecl CreatePlateTexture(const char* text, int city) {
  const LetterSheet sheet = ReadSheet(PlateSheet);
  if (!IsSharp(sheet)) return OriginalPlateTexture(text, city);

  return CreateLetterTexture(PlateSheet, sheet,
                             FindCells(PlateLetterCell, text, LettersOnPlate),
                             WithoutOpacity, text);
}

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
  if (reason == DLL_PROCESS_ATTACH && IsRunning()) {
    RedirectFunction(SignTextureFunction, SignTextureStart, &CreateSignTexture);
    RedirectFunction(PlateTextureFunction, PlateTextureStart,
                     &CreatePlateTexture);
  }
  return TRUE;
}
