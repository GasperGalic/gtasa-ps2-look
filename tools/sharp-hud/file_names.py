import re

NOT_IN_A_FILE_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def checked_file_name(name: str) -> str:
    if NOT_IN_A_FILE_NAME.search(name):
        raise ValueError(f"This name is not safe for a file: {name!r}")

    return name
