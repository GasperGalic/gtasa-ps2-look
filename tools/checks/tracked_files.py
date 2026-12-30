import os
import subprocess
from pathlib import Path


def tracked_files(folder: Path, *patterns: str) -> list[Path]:
    command = ["git", "ls-files", "-z", "--", *patterns]
    listing = subprocess.check_output(command, cwd=folder)

    return [Path(name) for name in os.fsdecode(listing).split("\0") if name]
