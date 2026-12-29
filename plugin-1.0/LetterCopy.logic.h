#pragma once
#include <stddef.h>
#include <string.h>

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

inline int CopiesDownToOriginal(int sheetWidth) {
  int copies = 1;

  for (int width = sheetWidth; width > OriginalSheetWidth; width /= 2) {
    copies++;
  }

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
