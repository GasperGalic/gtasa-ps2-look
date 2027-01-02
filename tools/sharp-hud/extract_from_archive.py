import re
import struct
import sys
from collections.abc import Iterator
from pathlib import Path

from file_names import checked_file_name

SECTOR = 2048
WEAPON_DICTIONARY_LIMIT = 200 * SECTOR
WEAPON_ICON_NAME = re.compile(rb"icon\0", re.IGNORECASE)


def read_dictionaries(archive_path: str) -> Iterator[tuple[str, bytes]]:
    with open(archive_path, "rb") as archive:
        magic, count = struct.unpack("<4sI", archive.read(8))
        if magic != b"VER2":
            raise ValueError(f"{archive_path} is not a San Andreas archive")

        entries = [
            struct.unpack("<IHH24s", archive.read(32)) for _ in range(count)
        ]

        for offset, streaming, size, name in entries:
            name = name.split(b"\0")[0].decode("latin1").lower()
            if name.endswith(".txd"):
                archive.seek(offset * SECTOR)
                yield (
                    checked_file_name(name),
                    archive.read((streaming or size) * SECTOR),
                )


def has_weapon_icon(dictionary: bytes) -> bool:
    is_small = len(dictionary) <= WEAPON_DICTIONARY_LIMIT
    return is_small and WEAPON_ICON_NAME.search(dictionary) is not None


def extract(archive_path: str, map_folder: str, weapon_folder: str) -> None:
    for folder in (map_folder, weapon_folder):
        Path(folder).mkdir(parents=True, exist_ok=True)

    for name, data in read_dictionaries(archive_path):
        if name.startswith("radar"):
            Path(map_folder, name).write_bytes(data)
        elif has_weapon_icon(data):
            Path(weapon_folder, name).write_bytes(data)


if __name__ == "__main__":
    extract(*sys.argv[1:4])
