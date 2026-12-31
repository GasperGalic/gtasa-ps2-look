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
    write_folder,
)
from plugins import folder_problem, write_problem

FOLDER = "PS2 car decals"
SULTAN, SANDKING, BANGER = "sultan.txd", "sandking.txd", "bloodra.txd"
NAMES, NUMBERS = b"sultan92stickers128", b"bloodra92numbers"
ORIGINAL_FILES = {
    SULTAN: "4f1702f338594ef3f720fd0441258212721ad40f8b59901b48a30922bbd257c9",
    SANDKING: (
        "3a481bec5faad44caa3be308d6cb1277d7f6cf7e8abe487e4a45d305062a8011"
    ),
    BANGER: "f2ad6f0da7f72f995a06f4bcb2e7517d2e2f0ae5d78280124f819385dc881123",
}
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


def is_known(content: bytes, expected: str) -> bool:
    return hashlib.sha256(content).hexdigest() == expected


def read_mod(path: Path) -> bytes:
    content = path.read_bytes()
    if not is_known(content, MOD_DIGEST):
        raise RefusedError(f"This is not the known file of the mod: {path}")

    return content


def corrected_files(game: Path, mod_file: Path | None) -> dict[str, bytes]:
    files = read_dictionaries(game / "models" / "gta3.img")
    needed = (SULTAN, SANDKING, BANGER) if mod_file else (SULTAN, SANDKING)

    for name in needed:
        if not is_known(files.get(name, b""), ORIGINAL_FILES[name]):
            raise RefusedError(f"{name} in models\\gta3.img is not original.")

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
