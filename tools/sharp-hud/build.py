import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent


def run(script: str, *arguments: object) -> None:
    subprocess.run(
        [sys.executable, HERE / script, *map(str, arguments)], check=True
    )


def build(game: str, output: str, enlarger: str) -> None:
    models = Path(game) / "models"
    minimap, weapons, text, menus, moon, tags, plates = (
        Path(output) / name
        for name in (
            "Sharp minimap",
            "Sharp weapon icons",
            "Sharp text",
            "Sharp menus",
            "Sharp moon",
            "Sharp gang tags",
            "Sharp plates",
        )
    )

    for target in (minimap, weapons, text, menus, moon, tags, plates):
        target.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)

        run(
            "extract_from_archive.py",
            models / "gta3.img",
            work / "map",
            work / "weapons",
        )
        run("join_map.py", work / "map", work / "map.png")
        run(
            "sharpen_map.py", work / "map.png", enlarger, work / "sharp_map.png"
        )
        run("build_map_tiles.py", work / "sharp_map.png", minimap)
        run(
            "sharpen_hud_icons.py",
            models / "hud.txd",
            minimap / "hud.txd",
            work / "preview.png",
        )
        run("sharpen_weapon_icons.py", work / "weapons", weapons)
        run("sharpen_fonts.py", models / "fonts.txd", text / "fonts.txd")
        run("sharpen_menu_pictures.py", models, enlarger, menus)
        run(
            "sharpen_moon.py",
            models / "particle.txd",
            enlarger,
            moon / "particle.txd",
        )
        run("sharpen_gang_tags.py", models / "gta3.img", tags)
        run(
            "sharpen_plates.py",
            models / "generic" / "vehicle.txd",
            plates / "vehicle.txd",
        )


build(*sys.argv[1:4])
