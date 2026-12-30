#pragma once

const char OriginalSaveFolder[] = "\\GTA San Andreas User Files";
const char SeparateSaveFolder[] = "\\GTA San Andreas 1.0 User Files";

const int BytesInNamePart = 4;
const int SeparateNameParts = 8;
static_assert(sizeof SeparateSaveFolder == SeparateNameParts * BytesInNamePart,
              "The game must copy the full name with its end mark.");

enum class SaveFolderChange { LengthAndName, NameOnly, NotSupported };

inline SaveFolderChange ChooseSaveFolderChange(bool copiesOriginalLength,
                                               bool isFunctionReplaced) {
  if (copiesOriginalLength) return SaveFolderChange::LengthAndName;
  if (isFunctionReplaced) return SaveFolderChange::NameOnly;

  return SaveFolderChange::NotSupported;
}
