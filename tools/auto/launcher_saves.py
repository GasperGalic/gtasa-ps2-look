import hashlib
import json
import sys
from pathlib import Path

LAUNCHER_FOLDER = Path.home() / "Documents" / "GTA San Andreas User Files"

type Hashes = dict[str, str]


def hashes_of(folder: Path) -> Hashes:
    return {
        path.relative_to(folder).as_posix(): hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }


def changed_files(before: Hashes, after: Hashes) -> list[str]:
    names = sorted(before.keys() | after.keys())
    return [name for name in names if before.get(name) != after.get(name)]


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[1] not in ("record", "compare"):
        sys.exit("Use: launcher_saves (record | compare) <record file>")

    command, record = sys.argv[1], Path(sys.argv[2])
    hashes = hashes_of(LAUNCHER_FOLDER)
    if not hashes:
        sys.exit("The folder with the launcher saves has no files.")

    if command == "record":
        record.write_text(json.dumps(hashes, indent=2), encoding="utf-8")
        print(f"Recorded files: {len(hashes)}")
        return 0

    before = json.loads(record.read_text(encoding="utf-8"))
    changed = changed_files(before, hashes)
    print(f"Compared files: {len(hashes)}, changed: {len(changed)}")
    for name in changed:
        print(name)

    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
