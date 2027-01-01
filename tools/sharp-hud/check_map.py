import sys

import numpy as np
from map_faults import map_faults
from PIL import Image

WORST_AREAS = 12


def main() -> None:
    original, enlarged = (
        np.asarray(Image.open(path).convert("RGB")) for path in sys.argv[1:3]
    )
    faults = map_faults(original, enlarged)

    print(
        f"false lines {sum(f.false_lines for f in faults)}"
        f" | joined buildings {sum(f.joined_buildings for f in faults)}"
        f" | wrong pixels {sum(f.wrong_pixels for f in faults)}"
    )

    for area in sorted(faults, reverse=True)[:WORST_AREAS]:
        print(
            f"column {area.column} row {area.row}: "
            f"{area.false_lines} false lines, {area.joined_buildings} joined, "
            f"{area.wrong_pixels} wrong pixels"
        )


if __name__ == "__main__":
    main()
