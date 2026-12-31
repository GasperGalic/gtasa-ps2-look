import struct
import sys
from collections.abc import Iterator
from pathlib import Path

from parked_cars import (
    ARCHIVE_ENTRY,
    ARCHIVE_START,
    SECTOR,
    RefusedError,
    digest,
    write_folder,
)
from plugins import folder_problem, write_problem

FOLDER = "PS2 car decals"
SOURCE, TARGET = "sultan.txd", "sandking.txd"
DECALS = b"sultan92stickers128"
GAME_DIGEST = "5a36ba100fc982c37ebf656f3d5e629edb8aee4e342b8fd83ffb68ef97409952"

SECTION = struct.Struct("<III")
TEXTURE_KIND = 0x15
FILTER, NAME = slice(28, 32), slice(32, 64)


def read_dictionaries(archive_path: Path) -> dict[str, bytes]:
    files = {}

    with archive_path.open("rb") as archive:
        _, count = ARCHIVE_START.unpack(archive.read(ARCHIVE_START.size))
        entries = archive.read(ARCHIVE_ENTRY.size * count)

        for offset, streaming, size, name in ARCHIVE_ENTRY.iter_unpack(entries):
            file = name.split(b"\0")[0].decode("latin1").lower()
            if file in (SOURCE, TARGET):
                archive.seek(offset * SECTOR)
                content = archive.read((streaming or size) * SECTOR)
                files[file] = next(sections(content))

    return files


def sections(data: bytes) -> Iterator[bytes]:
    start = 0

    while start + SECTION.size <= len(data):
        _, size, _ = SECTION.unpack_from(data, start)
        end = start + SECTION.size + size

        yield data[start:end]
        start = end


def is_decals(section: bytes) -> bool:
    kind, _, _ = SECTION.unpack_from(section)
    if kind != TEXTURE_KIND:
        return False

    return section[NAME].split(b"\0")[0] == DECALS


def with_filter_of(old: bytes, new: bytes) -> bytes:
    return new[: FILTER.start] + old[FILTER] + new[FILTER.stop :]


def with_decals(target: bytes, source: bytes) -> bytes:
    decals = next(filter(is_decals, sections(source[SECTION.size :])))

    body = b"".join(
        with_filter_of(section, decals) if is_decals(section) else section
        for section in sections(target[SECTION.size :])
    )

    kind, _, version = SECTION.unpack_from(target)
    return SECTION.pack(kind, len(body), version) + body


def corrected_files(game: Path) -> dict[str, bytes]:
    files = read_dictionaries(game / "models" / "gta3.img")
    if digest(files) != GAME_DIGEST:
        raise RefusedError(
            "The pictures of the cars in models\\gta3.img are not original."
        )

    return {TARGET: with_decals(files[TARGET], files[SOURCE])}


def add_car_decals(game: Path) -> str:
    problem = folder_problem(game) or write_problem(game)
    if problem:
        raise RefusedError(problem)

    mods = game / "modloader"
    if not mods.is_dir():
        raise RefusedError("Install Mod Loader first.")

    return write_folder(mods / FOLDER, corrected_files(game))


def main() -> int:
    if len(sys.argv) != 2:
        sys.exit("Use: car_decals.py <game folder>")

    try:
        print(add_car_decals(Path(sys.argv[1])))
    except (RefusedError, OSError, struct.error) as error:
        sys.exit(f"Stopped. {error}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
