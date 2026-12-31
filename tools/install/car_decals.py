import hashlib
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
SULTAN, SANDKING, BANGER = "sultan.txd", "sandking.txd", "bloodra.txd"
NAMES, NUMBERS = b"sultan92stickers128", b"bloodra92numbers"
GAME_DIGEST = "06a06acaa80e5ee0d4d5bd4eb20c8d8843d9fd96d13e822d2fd41ba9bf8d9463"
MOD_DIGEST = "dd6dd4624c347d99cc34bb9bd0d1e8984c5ad36c29a42de01afc52264dcee326"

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
            if file in (SULTAN, SANDKING, BANGER):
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


def is_picture(section: bytes, name: bytes) -> bool:
    kind, _, _ = SECTION.unpack_from(section)
    if kind != TEXTURE_KIND:
        return False

    return section[NAME].split(b"\0")[0] == name


def with_filter_of(old: bytes, new: bytes) -> bytes:
    return new[: FILTER.start] + old[FILTER] + new[FILTER.stop :]


def with_picture(target: bytes, source: bytes, name: bytes) -> bytes:
    picture = next(
        section
        for section in sections(source[SECTION.size :])
        if is_picture(section, name)
    )

    body = b"".join(
        with_filter_of(section, picture)
        if is_picture(section, name)
        else section
        for section in sections(target[SECTION.size :])
    )

    kind, _, version = SECTION.unpack_from(target)
    return SECTION.pack(kind, len(body), version) + body


def read_mod(path: Path) -> bytes:
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != MOD_DIGEST:
        raise RefusedError(f"This is not the known file of the mod: {path}")

    return content


def corrected_files(game: Path, mod_file: Path | None) -> dict[str, bytes]:
    files = read_dictionaries(game / "models" / "gta3.img")
    if digest(files) != GAME_DIGEST:
        raise RefusedError(
            "The pictures of the cars in models\\gta3.img are not original."
        )

    corrected = {SANDKING: with_picture(files[SANDKING], files[SULTAN], NAMES)}
    if mod_file:
        corrected[BANGER] = with_picture(
            files[BANGER], read_mod(mod_file), NUMBERS
        )

    return corrected


def add_car_decals(game: Path, mod_file: Path | None = None) -> str:
    problem = folder_problem(game) or write_problem(game)
    if problem:
        raise RefusedError(problem)

    mods = game / "modloader"
    if not mods.is_dir():
        raise RefusedError("Install Mod Loader first.")

    return write_folder(mods / FOLDER, corrected_files(game, mod_file))


def main() -> int:
    if len(sys.argv) not in (2, 3):
        sys.exit("Use: car_decals.py <game folder> [<bloodra.txd of the mod>]")

    try:
        print(add_car_decals(*map(Path, sys.argv[1:])))
    except (RefusedError, OSError, struct.error) as error:
        sys.exit(f"Stopped. {error}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
