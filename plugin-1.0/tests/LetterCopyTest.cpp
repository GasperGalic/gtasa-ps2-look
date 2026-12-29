#include <stdio.h>

#include "LetterCopy.logic.h"

const int RowsInSheet = 3;
const Pixel Padding = ~0u;
const Pixel Opaque = 255u << 24;
const Pixel RaisedHalfOpaque = 160u << 24;
const Pixel FaintestVisible = 140u << 24;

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

static bool TestSmallerCopies() {
  const Picture picture = {
      4, 2, {Opaque, 0, 0x10, 0x20, Opaque, 0, 0x30, 0x40}};

  const Picture half = HalfSize(picture);
  const Picture smallest = HalfSize(HalfSize(half));

  return Expect(half.width == 2 && half.height == 1 &&
                    half.pixels == std::vector<Pixel>{RaisedHalfOpaque, 0x28},
                "a smaller copy keeps the brightness") &&
         Expect(smallest.pixels.size() == 1, "the smallest copy has one pixel");
}

static bool TestThinLines() {
  const int letterWidth = 32, lineStart = 2, lineEnd = 6;
  Picture picture = {letterWidth, letterWidth, {}};

  for (int i = 0; i < letterWidth * letterWidth; i++) {
    const int x = i % letterWidth;
    picture.pixels.push_back(x >= lineStart && x < lineEnd ? Opaque : 0);
  }

  const Picture smallest = HalfSize(HalfSize(picture));
  return Expect(smallest.pixels[0] >= FaintestVisible &&
                    smallest.pixels[1] >= FaintestVisible,
                "a thin line between two pixels stays visible");
}

static bool TestSmallestCopy() {
  return Expect(CopiesDownToOriginal(DrawSheet(1).sheet) == 1 &&
                    CopiesDownToOriginal(DrawSheet(4).sheet) == 3 &&
                    CopiesDownToOriginal(DrawSheet(8).sheet) == 4,
                "the smallest copy has the size of the original letters");
}

int main() {
  if (!TestLetters() || !TestOriginalPictures() || !TestSmallerCopies() ||
      !TestThinLines() || !TestSmallestCopy())
    return 1;

  printf("Sharp letters: the letters and their smaller copies are correct\n");
  return 0;
}
