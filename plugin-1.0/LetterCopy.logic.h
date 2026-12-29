#pragma once
#include <stddef.h>
#include <string.h>

#include <algorithm>
#include <vector>

typedef unsigned int Pixel;

const int LettersInRow = 4;
const int OriginalLetterWidth = 8;
const int OriginalSheetWidth = LettersInRow * OriginalLetterWidth;

struct LetterCell {
  int column, row;
};

struct LetterSheet {
  const unsigned char* pixels;
  int width, height, bytesInRow;
};

struct Picture {
  int width, height;
  std::vector<Pixel> pixels;
};

inline bool IsSharp(const LetterSheet& sheet) {
  return sheet.pixels && sheet.width > OriginalSheetWidth &&
         sheet.width % OriginalSheetWidth == 0 &&
         sheet.bytesInRow >= sheet.width * (int)sizeof(Pixel);
}

inline int CopiesDownToOriginal(const LetterSheet& sheet) {
  int copies = 1;

  for (int width = sheet.width; width > OriginalSheetWidth; width /= 2)
    copies++;
  return copies;
}

inline Picture JoinLetters(const LetterSheet& sheet,
                           const std::vector<LetterCell>& letters) {
  const int width = sheet.width / LettersInRow;
  const int height = width * 2;

  Picture text = {width * (int)letters.size(), height, {}};
  text.pixels.resize((size_t)text.width * height);

  for (size_t i = 0; i < letters.size(); i++) {
    const int top = letters[i].row * height;
    if (top + height > sheet.height) continue;

    for (int y = 0; y < height; y++) {
      const unsigned char* from = sheet.pixels +
                                  (size_t)(top + y) * sheet.bytesInRow +
                                  letters[i].column * width * sizeof(Pixel);
      Pixel* to = &text.pixels[(size_t)y * text.width + i * width];

      memcpy(to, from, width * sizeof(Pixel));
    }
  }

  return text;
}

inline Pixel AverageOfTwoColours(const Pixel (&pixels)[4], int shift) {
  const Pixel twoColours = 0xFF << 16 | 0xFF;
  const Pixel roundUp = 2 << 16 | 2;
  Pixel sum = roundUp;

  for (Pixel pixel : pixels) sum += pixel >> shift & twoColours;
  return sum >> 2 & twoColours;
}

inline Pixel Average(const Pixel (&pixels)[4]) {
  return AverageOfTwoColours(pixels, 0) | AverageOfTwoColours(pixels, 8) << 8;
}

inline Pixel KeepThinLines(Pixel pixel) {
  const int opacityBits = 24;
  const Pixel opacity = pixel >> opacityBits;
  const Pixel raised = std::min<Pixel>(255, opacity * 5 / 4);

  return (pixel & ~(255u << opacityBits)) | raised << opacityBits;
}

inline Picture HalfSize(const Picture& large) {
  Picture small = {
      std::max(1, large.width / 2), std::max(1, large.height / 2), {}};
  small.pixels.reserve((size_t)small.width * small.height);

  for (int y = 0; y < small.height; y++) {
    const size_t top = (size_t)std::min(y * 2, large.height - 1) * large.width;
    const size_t bottom =
        (size_t)std::min(y * 2 + 1, large.height - 1) * large.width;

    for (int x = 0; x < small.width; x++) {
      const int left = std::min(x * 2, large.width - 1);
      const int right = std::min(x * 2 + 1, large.width - 1);

      const Pixel average =
          Average({large.pixels[top + left], large.pixels[top + right],
                   large.pixels[bottom + left], large.pixels[bottom + right]});
      small.pixels.push_back(KeepThinLines(average));
    }
  }

  return small;
}
