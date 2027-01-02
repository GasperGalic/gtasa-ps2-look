import hashlib
import math
import struct
import sys
import zipfile
from collections.abc import Mapping
from pathlib import Path

from plugins import folder_problem, write_problem

FOLDER = "PS2 parked cars"
PACK_MODS = "to GTA San Andreas folder/modloader"
PACK_PARTS = {
    f"{PACK_MODS}/PS2 Parked Cars/gta3.img": tuple(
        f"countrye_stream{number}.ipl" for number in range(14) if number != 2
    ),
    f"{PACK_MODS}/PS2 Map + Fix/gta3 img": ("las2_stream0.ipl",),
}
MAP_FILES = tuple(name for names in PACK_PARTS.values() for name in names)
PACK_DIGEST = "58e8c52708499ac682e740891162fa02e7df71201d453ee501e14b9b3b991bc9"
GAME_DIGEST = "182d56557c2a832d83f37e70d1e11f3ade484bcf068d529f66510cc608f5c807"

SECTOR = 2048
ARCHIVE_START = struct.Struct("<4sI")
ARCHIVE_ENTRY = struct.Struct("<IHH24s")
MAP_START = struct.Struct("<4s18I")
OBJECT_COUNT, PLACE_COUNT, PLACES_OFFSET = 1, 5, 15
OBJECT_SIZE, PLACE_SIZE = 40, 48
SAME_PLACE_METRES = 1.0
LARGEST_MAP_FILE = 1024 * 1024
SAFE_COMPRESSION = (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)


class RefusedError(Exception):
    pass


def digest(files: Mapping[str, bytes]) -> str:
    total = hashlib.sha256()
    for name, content in sorted(files.items()):
        total.update(name.encode())
        total.update(hashlib.sha256(content).digest())

    return total.hexdigest()


def read_small_file(archive: zipfile.ZipFile, name: str) -> bytes:
    if archive.getinfo(name).compress_type not in SAFE_COMPRESSION:
        raise RefusedError(f"The mod pack has an unknown compression: {name}")

    with archive.open(name) as file:
        content = file.read(LARGEST_MAP_FILE + 1)

    if len(content) > LARGEST_MAP_FILE:
        raise RefusedError(f"The mod pack has a file that is too large: {name}")

    return content


def read_pack(pack: Path) -> dict[str, bytes]:
    try:
        with zipfile.ZipFile(pack) as archive:
            return {
                name: read_small_file(archive, f"{folder}/{name}")
                for folder, names in PACK_PARTS.items()
                for name in names
            }
    except (OSError, KeyError, zipfile.BadZipFile) as error:
        raise RefusedError(f"The mod pack cannot be used: {error}") from error


def read_game(archive_path: Path) -> dict[str, bytes]:
    files = {}

    with archive_path.open("rb") as archive:
        _, count = ARCHIVE_START.unpack(archive.read(ARCHIVE_START.size))
        entries = archive.read(ARCHIVE_ENTRY.size * count)

        for offset, streaming, size, name in ARCHIVE_ENTRY.iter_unpack(entries):
            file = name.split(b"\0")[0].decode("latin1").lower()
            if file in MAP_FILES:
                archive.seek(offset * SECTOR)
                files[file] = archive.read((streaming or size) * SECTOR)

    return files


def places_in(map_file: bytes) -> list[bytes]:
    header = MAP_START.unpack_from(map_file)
    start = header[PLACES_OFFSET]

    return [
        map_file[start + PLACE_SIZE * i : start + PLACE_SIZE * (i + 1)]
        for i in range(header[PLACE_COUNT])
    ]


def position(place: bytes) -> tuple[float, float, float]:
    x, y, z = struct.unpack_from("<3f", place)
    return x, y, z


def missing_places(ours: list[bytes], pack: list[bytes]) -> list[bytes]:
    known = [position(place) for place in ours]

    return [
        place
        for place in pack
        if all(
            math.dist(position(place), other) > SAME_PLACE_METRES
            for other in known
        )
    ]


def with_places(map_file: bytes, places: list[bytes]) -> bytes:
    header = list(MAP_START.unpack_from(map_file))
    objects_end = MAP_START.size + OBJECT_SIZE * header[OBJECT_COUNT]

    header[PLACE_COUNT] = len(places)
    header[PLACES_OFFSET] = objects_end

    objects = map_file[MAP_START.size : objects_end]
    return MAP_START.pack(*header) + objects + b"".join(places)


def add_missing_places(ours: bytes, pack: bytes) -> bytes:
    present = places_in(ours)
    return with_places(ours, present + missing_places(present, places_in(pack)))


def new_map_files(game: Path, pack: Path) -> dict[str, bytes]:
    pack_files = read_pack(pack)
    if digest(pack_files) != PACK_DIGEST:
        raise RefusedError(
            "The map files in the mod pack are not the known ones."
        )

    game_files = read_game(game / "models" / "gta3.img")
    if digest(game_files) != GAME_DIGEST:
        raise RefusedError(
            "The map files in models\\gta3.img are not original."
        )

    return {
        name: add_missing_places(game_files[name], pack_files[name])
        for name in MAP_FILES
    }


def write_folder(folder: Path, files: Mapping[str, bytes]) -> str:
    if folder.exists():
        present = {path.name: path.read_bytes() for path in folder.iterdir()}
        if present == files:
            return "Nothing to change."

        raise RefusedError(
            f"Delete this folder first, it is different: {folder}"
        )

    folder.mkdir()
    for name, content in files.items():
        (folder / name).write_bytes(content)

    return f"Made the folder: {folder}"


def add_parked_cars(game: Path, pack: Path) -> str:
    problem = folder_problem(game) or write_problem(game)
    if problem:
        raise RefusedError(problem)

    mods = game / "modloader"
    if not mods.is_dir():
        raise RefusedError("Install Mod Loader first.")

    return write_folder(mods / FOLDER, new_map_files(game, pack))


def main() -> int:
    if len(sys.argv) != 3:
        sys.exit("Use: parked_cars.py <game folder> <zip file of the mod pack>")

    try:
        print(add_parked_cars(Path(sys.argv[1]), Path(sys.argv[2])))
    except (RefusedError, OSError, struct.error) as error:
        sys.exit(f"Stopped. {error}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
