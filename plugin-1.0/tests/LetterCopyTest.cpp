#include <stdio.h>

#include "LetterCopy.logic.h"

const int RowsInSheet = 3;
const Pixel Padding = ~0u;

static bool Expect(bool isTrue, const char* promise) {
  if (!isTrue) printf("Not true: %s.\n", promise);
  return isTrue;
}

static Pixel PixelAt(int x, int y) { return (Pixel)(y << 16 | x); }

struct DrawnSheet {
  std::vector<Pixel> pixels;
  LetterSheet sheet;
};

static DrawnSheet DrawSheet(int scale) {
  const int width = OriginalSheetWidth * scale;
  const int height = OriginalLetterWidth * 2 * scale * RowsInSheet;
  const int pixelsInRow = width + 5;

  DrawnSheet drawn = {std::vector<Pixel>(pixelsInRow * height, Padding), {}};
  for (int y = 0; y < height; y++) {
    for (int x = 0; x < width; x++)
      drawn.pixels[y * pixelsInRow + x] = PixelAt(x, y);
  }

  drawn.sheet = {(const unsigned char*)drawn.pixels.data(), width, height,
                 pixelsInRow * (int)sizeof(Pixel)};
  return drawn;
}

static bool TestLetters() {
  const DrawnSheet drawn = DrawSheet(4);
  const Picture text = JoinLetters(drawn.sheet, {{3, 2}, {0, 1}, {1, 9}});

  const int width = 32, height = 64;
  bool isCorrect = text.width == 3 * width && text.height == height;

  for (int y = 0; isCorrect && y < height; y++) {
    for (int x = 0; x < width; x++) {
      const Pixel* row = &text.pixels[y * text.width];
      isCorrect = isCorrect && row[x] == PixelAt(3 * width + x, 128 + y) &&
                  row[width + x] == PixelAt(x, 64 + y) &&
                  row[2 * width + x] == 0;
    }
  }

  return Expect(isCorrect, "each letter comes from its own cell");
}

static bool TestOriginalPictures() {
  LetterSheet broken = DrawSheet(8).sheet;
  broken.bytesInRow = OriginalSheetWidth;
  const DrawnSheet original = DrawSheet(1), sharp = DrawSheet(8);

  return Expect(!IsSharp(original.sheet) && !IsSharp({}) && !IsSharp(broken),
                "the game draws the original pictures itself") &&
         Expect(IsSharp(sharp.sheet), "the plugin draws the sharp pictures");
}

static bool TestNumberOfCopies() {
  const bool stopsAtOriginal = CopiesDownToOriginal(32) == 1 &&
                               CopiesDownToOriginal(64) == 2 &&
                               CopiesDownToOriginal(128) == 3;

  return Expect(stopsAtOriginal, "the smallest copy has the original size");
}

static bool TestOriginalSize() {
  const DrawnSheet original = DrawSheet(1);
  const Picture text = JoinLetters(original.sheet, {{2, 1}, {0, 0}});

  const int width = OriginalLetterWidth, height = 2 * width;
  bool isSame = text.width == 2 * width && text.height == height;

  for (int y = 0; isSame && y < height; y++) {
    for (int x = 0; x < width; x++) {
      const Pixel* row = &text.pixels[y * text.width];
      isSame = isSame && row[x] == PixelAt(2 * width + x, height + y) &&
               row[width + x] == PixelAt(x, y);
    }
  }

  return Expect(isSame, "a far sign has the same letters as the original");
}

int main() {
  if (!TestLetters() || !TestOriginalPictures() || !TestOriginalSize() ||
      !TestNumberOfCopies())
    return 1;

  printf("Sharp letters: the letters and their smaller copies are correct\n");
  return 0;
}
