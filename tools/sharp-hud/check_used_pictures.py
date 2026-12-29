import re
import struct
import sys
from collections.abc import Iterator, Set
from pathlib import Path

ENTRY = struct.Struct("<IHH24s")
FOUND_PICTURE = re.compile(
    r'^\s*Found file \[\w+\] "([^"]+\.txd)" with handler "([^"]+)"',
    re.IGNORECASE | re.MULTILINE,
)
ARCHIVE_HANDLER = "gta3.std.stream"


def names_in_archive(path: Path) -> set[str]:
    with path.open("rb") as archive:
        magic, count = struct.unpack("<4sI", archive.read(8))
        if magic != b"VER2":
            raise ValueError(f"{path} is not a San Andreas archive")

        entries = ENTRY.iter_unpack(archive.read(count * ENTRY.size))
        return {
            name.split(b"\0")[0].decode("latin1").lower()
            for *_, name in entries
        }


def unused_pictures(log: str, archived: Set[str]) -> Iterator[str]:
    for path, handler in FOUND_PICTURE.findall(log):
        name = path.replace("\\", "/").rsplit("/", 1)[-1].lower()
        if handler == ARCHIVE_HANDLER and name not in archived:
            yield path


def main() -> int:
    if len(sys.argv) != 2:
        sys.exit("Use: check_used_pictures <game folder>")

    game = Path(sys.argv[1])
    log = (game / "modloader" / "modloader.log").read_text(encoding="latin1")
    archives = (game / "models").glob("*.img")
    archived = set().union(*map(names_in_archive, archives))

    total = len(FOUND_PICTURE.findall(log))
    if total == 0:
        sys.exit("The log has no pictures. Start the game first.")

    unused = list(unused_pictures(log, archived))
    print(f"Picture files: {total}, not used by the game: {len(unused)}")
    for path in unused:
        print(path)

    return 1 if unused else 0


if __name__ == "__main__":
    sys.exit(main())
