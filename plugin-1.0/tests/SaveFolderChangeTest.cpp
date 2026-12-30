#include <stdio.h>
#include <string.h>

#include "SaveFolderChange.logic.h"

static bool Expect(bool isTrue, const char* promise) {
  if (!isTrue) printf("Not true: %s.\n", promise);
  return isTrue;
}

static bool TestFullName() {
  char path[100];
  memset(path, 'x', sizeof path);
  memcpy(path, SeparateSaveFolder, SeparateNameParts * BytesInNamePart);

  return Expect(strcmp(path, "\\GTA San Andreas 1.0 User Files") == 0,
                "the game copies the full name of the save folder") &&
         Expect(strcmp(SeparateSaveFolder, OriginalSaveFolder) != 0,
                "the saves of the launcher version stay separate");
}

static bool TestChange() {
  const SaveFolderChange withoutMods = ChooseSaveFolderChange(true, false);
  const SaveFolderChange modAfterUs = ChooseSaveFolderChange(true, true);
  const SaveFolderChange otherCode = ChooseSaveFolderChange(false, true);
  const SaveFolderChange unknown = ChooseSaveFolderChange(false, false);

  return Expect(withoutMods == SaveFolderChange::LengthAndName &&
                    modAfterUs == SaveFolderChange::LengthAndName,
                "the original code copies the longer name") &&
         Expect(otherCode == SaveFolderChange::NameOnly,
                "the function of a mod gets only the name") &&
         Expect(unknown == SaveFolderChange::NotSupported,
                "unknown code stays as it is");
}

int main() {
  if (!TestFullName() || !TestChange()) return 1;

  printf("Save folder: the name is full, unknown code stays as it is\n");
  return 0;
}
