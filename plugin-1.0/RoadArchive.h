#pragma once

#include <stdio.h>
#include <string.h>

#include <memory>
#include <vector>

#include "RoadFiles.logic.h"

inline bool IsRoadFile(const char* name) {
  const char* extension = strrchr(name, '.');
  return _strnicmp(name, "nodes", 5) == 0 && extension &&
         _stricmp(extension, ".dat") == 0;
}

inline RoadMap ReadRoadsFromArchive(const char* path) {
  struct Entry {
    unsigned int sector;
    unsigned short sectors, unused;
    char name[24];
  };
  const long sectorSize = 2048;

  std::unique_ptr<FILE, int (*)(FILE*)> archive(fopen(path, "rb"), &fclose);
  char mark[4];
  unsigned int count = 0;
  if (!archive || fread(mark, sizeof mark, 1, archive.get()) != 1 ||
      memcmp(mark, "VER2", sizeof mark) != 0 ||
      fread(&count, sizeof count, 1, archive.get()) != 1)
    return {};

  std::vector<Entry> roadFiles;
  for (unsigned int i = 0; i < count; i++) {
    Entry entry;
    if (fread(&entry, sizeof entry, 1, archive.get()) != 1) return {};
    entry.name[sizeof entry.name - 1] = 0;
    if (IsRoadFile(entry.name)) roadFiles.push_back(entry);
  }

  RoadFiles roads;
  for (const Entry& entry : roadFiles) {
    RoadFiles::Bytes bytes(entry.sectors * sectorSize);
    if (_fseeki64(archive.get(), entry.sector * 1LL * sectorSize, SEEK_SET) ||
        fread(bytes.data(), bytes.size(), 1, archive.get()) != 1 ||
        !roads.Add(bytes))
      return {};
  }

  return roads.Build();
}
